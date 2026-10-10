"""JSONL 持久化：按 type+tier 隔离。

详见 CLAUDE.md §4.7。
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Iterable

from ..memory.schema import MemoryItem, MemoryType, StorageTier
from ..runtime_paths import DATA_DIR


log = logging.getLogger(__name__)

def path_for(memory_type: MemoryType, storage_tier: StorageTier) -> Path:
    """每 (type, tier) 组合一个 JSONL 文件。"""
    return DATA_DIR / f"memories.{memory_type}.{storage_tier}.jsonl"


class JsonlStore:
    """按 type+tier 读写 JSONL。

    - append：追加一条（适合 working / episodic）
    - write_all：全量覆盖（适合定期 sync）
    - read：全量加载（教学规模 N<1万 够用）
    """

    @staticmethod
    def read(memory_type: MemoryType, storage_tier: StorageTier) -> list[MemoryItem]:
        p = path_for(memory_type, storage_tier)
        if not p.exists():
            return []
        items: list[MemoryItem] = []
        with open(p, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    items.append(MemoryItem(**json.loads(line)))
                except Exception as e:
                    log.warning("skip bad jsonl %s:%d: %s", p.name, line_no, e)
        return items

    @staticmethod
    def write_all(
        memory_type: MemoryType,
        storage_tier: StorageTier,
        items: Iterable[MemoryItem],
    ) -> None:
        p = path_for(memory_type, storage_tier)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".jsonl.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            for it in items:
                f.write(it.model_dump_json() + "\n")
        tmp.replace(p)
        log.info("wrote %d items to %s", len(list(items) if isinstance(items, list) else list(items)), p.name)
