"""向量持久化：npy 文件 + 余弦相似度检索。

详见 CLAUDE.md §4.8。
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

import numpy as np

from ..runtime_paths import DATA_DIR


log = logging.getLogger(__name__)

from ..runtime_paths import AccountPath
VECTORS_PATH = AccountPath("vectors.npy")
from ..runtime_paths import AccountPath
INDEX_PATH = AccountPath("index.json")


class VectorStore:
    """单例向量存储。

    - vectors.npy：shape=(N, D) float32
    - index.json ：{count, dimension, model, ids: list[str]}

    仅 `semantic` 与 `procedural`（长期档位）走 npy 索引。
    """

    def __init__(self) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.vectors: Optional[np.ndarray] = None
        self.index: dict = {"count": 0, "dimension": 0, "model": "", "ids": []}
        self._load()

    def _load(self) -> None:
        if VECTORS_PATH.exists():
            try:
                self.vectors = np.load(VECTORS_PATH)
                log.info("loaded vectors.npy shape=%s", self.vectors.shape)
            except Exception as e:
                log.warning("failed to load vectors.npy, will recreate: %s", e)
                self.vectors = None
        if INDEX_PATH.exists():
            try:
                with open(INDEX_PATH, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                # ids 列表必须和 vectors 行数一致
                if self.vectors is not None and len(loaded.get("ids", [])) == self.vectors.shape[0]:
                    self.index = loaded
                else:
                    log.warning("index size != vectors size, resetting index")
                    self._rebuild_index()
            except Exception as e:
                log.warning("failed to load index.json: %s", e)
                self._rebuild_index()

    def _rebuild_index(self) -> None:
        """用现有 vectors 重建一个空 ids 列表。"""
        n = self.vectors.shape[0] if self.vectors is not None else 0
        self.index = {
            "count": n,
            "dimension": self.vectors.shape[1] if self.vectors is not None else 0,
            "model": "",
            "ids": [""] * n,
        }
        self._save_index()

    def _save_index(self) -> None:
        with open(INDEX_PATH, "w", encoding="utf-8") as f:
            json.dump(self.index, f, indent=2, ensure_ascii=False)

    def _save_vectors_atomic(self) -> None:
        """写 tmp + rename 原子化。

        注意：np.save 默认会添加 .npy 后缀——这里直接用二进制文件绕过。
        """
        if self.vectors is None:
            return
        tmp = VECTORS_PATH.with_suffix(".tmp")
        with open(tmp, "wb") as f:
            np.save(f, self.vectors)
        tmp.replace(VECTORS_PATH)

    def add(self, id: str, vector: list[float], *, model: str = "", dimension: int = 0) -> int:
        """添加一条向量，返回 vector_id（行索引）。"""
        v = np.asarray(vector, dtype=np.float32).reshape(1, -1)
        if self.vectors is None or self.vectors.size == 0:
            self.vectors = v
        elif v.shape[1] != self.vectors.shape[1]:
            # 维度变化（如从 mock 32 维切到真实 embedding）→ 自动重建索引。
            # 旧向量与新模型不兼容，清空后从新向量重建（教学演示可接受，需重新 seed）。
            log.warning(
                "embedding dimension changed (%s -> %s), rebuilding vector index",
                self.vectors.shape[1], v.shape[1],
            )
            self.vectors = v
            self.index = {"count": 0, "dimension": v.shape[1], "model": model, "ids": []}
        else:
            self.vectors = np.vstack([self.vectors, v])
        self.index["ids"].append(id)
        self.index["count"] = len(self.index["ids"])
        self.index["dimension"] = dimension or self.vectors.shape[1]
        if model:
            self.index["model"] = model
        new_vid = len(self.index["ids"]) - 1
        self._save_vectors_atomic()
        self._save_index()
        return new_vid

    def search(self, query: list[float], top_k: int = 5) -> list[tuple[str, float, int]]:
        """余弦相似度 top-k。返回 [(id, score, vector_id), ...]。"""
        if self.vectors is None or len(self.vectors) == 0:
            return []
        q = np.asarray(query, dtype=np.float32).reshape(1, -1)
        if q.shape[1] != self.vectors.shape[1]:
            return []  # 维度不一致，跳过
        v_norm = self.vectors / np.maximum(np.linalg.norm(self.vectors, axis=1, keepdims=True), 1e-9)
        q_norm = q / max(float(np.linalg.norm(q)), 1e-9)
        sims = (v_norm @ q_norm.T).flatten()
        idx = np.argsort(-sims)[:top_k]
        ids = self.index["ids"]
        return [(ids[i], float(sims[i]), int(i)) for i in idx]

    def rebuild_with(self, kept: dict[int, list[float]], model: str = "") -> None:
        """用保留的 {vector_id: vector} 重建整个矩阵（删除记忆后消除孤儿行）。"""
        if kept:
            ids = sorted(kept.keys())
            mat = np.vstack([kept[i] for i in ids]).astype(np.float32)
            self.vectors = mat
            self.index = {"count": len(ids), "dimension": int(mat.shape[1]), "model": model,
                          "ids": [str(i) for i in ids]}
        else:
            self.vectors = None
            self.index = {"count": 0, "dimension": 0, "model": model, "ids": []}
        self._save_vectors_atomic()
        self._save_index()

    def clear(self) -> None:
        """清空所有向量（教学用）。"""
        self.vectors = None
        self.index = {"count": 0, "dimension": 0, "model": "", "ids": []}
        for p in (VECTORS_PATH, INDEX_PATH):
            if p.exists():
                p.unlink()


# 单例
from ..runtime_paths import ScopedProxy
vector_store = ScopedProxy(VectorStore)
