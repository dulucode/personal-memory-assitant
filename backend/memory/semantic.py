"""Semantic Memory：个人档案持久记忆（category + 向量索引）。

写入来源三路：手动录入 / 聊天自动抽取 / 批量导入确认。
检索：优先 embedding 余弦；embedding 未配置或调用失败时退化为关键词打分，
保证系统在只有 DeepSeek 一个 API Key 时依然可用。
"""
from __future__ import annotations

import logging
import re
from typing import Optional

from ..events.bus import bus
from ..llm.client import llm_client
from ..persistence.jsonl_store import JsonlStore
from ..persistence.vector_store import vector_store
from .base import MemoryBase
from .importance import score_item, score_item_maybe_llm
from .schema import MemoryItem, now_ms
from .retrieval_index import index_for, invalidate, eligible, query_scope


log = logging.getLogger(__name__)


class SemanticMemory(MemoryBase):
    """语义记忆：个人档案条目 + embedding 索引。"""

    memory_type = "semantic"
    default_tier = "long"

    def __init__(self) -> None:
        self._items: list[MemoryItem] = []
        self._load()

    def _load(self) -> None:
        self._items = JsonlStore.read("semantic", "long")
        changed = False
        for it in self._items:
            if "importance_detail" not in (it.metadata or {}):
                score_item(it)
                changed = True
        if changed:
            self._persist()
        log.info("semantic loaded: %d items", len(self._items))

    def _persist(self) -> None:
        invalidate(self)
        try:
            JsonlStore.write_all("semantic", "long", self._items)
        except BaseException:
            self._items = JsonlStore.read("semantic", "long")
            invalidate(self)
            raise

    async def write(self, item: MemoryItem) -> MemoryItem:
        from .categories import resolve
        item.category = resolve(item.category) or 'other'
        item.memory_type = "semantic"
        item.storage_tier = "long"
        await score_item_maybe_llm(item)
        vec, dim = await llm_client.embed(item.text)
        if vec:
            if vector_store.vectors is not None and vector_store.vectors.shape[1] != dim:
                for existing in self._items:
                    existing.vector_id = None
            vid = vector_store.add(id=item.id, vector=vec, dimension=dim)
            item.vector_id = vid
        item.category = resolve(item.category) or 'other'
        self._items.append(item)
        self._persist()
        await bus.publish({
            "type": "write",
            "memory_type": "semantic",
            "storage_tier": "long",
            "summary": f"+1 档案 · {(item.text or '')[:40]!r}",
            "data": {"id": item.id, "category": item.category, "vector_id": item.vector_id},
        })
        return item

    async def update(self, item_id: str, patch: dict) -> Optional[MemoryItem]:
        """编辑档案条目：文本/类别/时间/标签/附件变化后重算重要度 + 重新 embedding。"""
        from .categories import resolve
        if 'category' in patch:
            patch = {**patch, 'category': resolve(patch['category']) or 'other'}
        item_id=self.resolve_id(item_id)
        original = next((x for x in self._items if x.id == item_id), None)
        if original is None:
            return None
        from .knowledge import fingerprint
        signature=fingerprint(original)
        it=original.model_copy(deep=True)
        for k in ("text", "summary", "category", "tags", "event_time", "attachments", "metadata"):
            if k in patch and patch[k] is not None:
                setattr(it, k, patch[k])
        it.updated_at = now_ms()
        score_item(it)
        # Category/title/source-only edits leave the embedded text unchanged.
        vec, dim = await llm_client.embed(it.text) if it.text != original.text else ([], 0)
        if it.text != original.text and not vec:
            it.vector_id = None
        current=next((x for x in self._items if x.id==item_id),None)
        if current is not original or fingerprint(current)!=signature:
            raise ValueError('记忆在更新期间发生变化，请重新读取后再保存')
        if vec:
            if vector_store.vectors is not None and vector_store.vectors.shape[1] != dim:
                for existing in self._items:
                    existing.vector_id = None
            vid = vector_store.add(id=it.id, vector=vec, dimension=dim)
            it.vector_id = vid
        it.category = resolve(it.category) or 'other'
        self._items=[it if x.id==item_id else x for x in self._items]
        self._persist()
        await bus.publish({
            "type": "write",
            "memory_type": "semantic",
            "storage_tier": "long",
            "summary": f"更新档案 · {(it.text or '')[:40]!r}",
            "data": {"id": it.id, "category": it.category},
        })
        return it

    async def reclassify(self, item_ids: list[str], category: str, *, remove_category: str | None = None) -> int:
        """Caller holds knowledge lock. Validate the entire batch and persist once; text vectors stay valid."""
        from .categories import require
        from .knowledge import history
        category = require(category)
        identities = set(item_ids)
        if not identities <= {it.id for it in self._items}:
            raise ValueError('部分记忆已删除或合并，请刷新后重新选择')
        replacements = []
        count = 0
        for original in self._items:
            if original.id not in identities or (original.category or 'other') == category:
                replacements.append(original)
                continue
            item = original.model_copy(deep=True)
            item.metadata['history'] = [*item.metadata.get('history', []), history(original, '用户调整记忆分类')]
            item.category = category
            item.updated_at = now_ms()
            score_item(item)
            replacements.append(item)
            count += 1
        from ..persistence.core_store import CoreStore
        with CoreStore().transaction():
            if count: JsonlStore.write_all('semantic', 'long', replacements)
            if remove_category is not None:
                from .categories import remove
                remove(remove_category)
        if count:
            self._items = replacements
            invalidate(self)
            await bus.publish({'type': 'write', 'memory_type': 'semantic', 'storage_tier': 'long',
                               'summary': f'调整 {count} 条记忆分类', 'data': {'category': category, 'count': count}})
        return count

    async def read(self, query: str, top_k: int = 5) -> list[MemoryItem]:
        if not self._items or not (query or '').strip() or top_k <= 0:
            return []
        vec, _ = await llm_client.embed(query)
        index=index_for(self)
        matrix=vector_store.vectors
        # A fixed pool prevents requested K from changing the first results.
        # Both lexical and vector routes contribute; missing/stale vectors still
        # have a lexical route, while archived and orphan rows cannot displace it.
        from datetime import date
        key=(query,id(matrix),len(matrix) if matrix is not None else 0,bool(vec),date.today())
        cache=getattr(self,'_retrieval_cache',{})
        if key not in cache:
            by_row=index.vector_rows
            scope=query_scope(query)
            allowed=[row for row,it in by_row.items() if eligible(it,query,profile=index.profiles[it.id],scope=scope)]
            hits=vector_store.search(vec,top_k=128,allowed_rows=allowed) if vec else []
            vector_hits=[(by_row[row].id,score) for identity,score,row in hits if row in by_row and by_row[row].id == identity]
            ranked=index.rank(query,vector_hits,limit=256)
            if len(cache)>=32:cache.clear()
            cache[key]=ranked;self._retrieval_cache=cache
        out=cache[key][:top_k]
        for item in out:item.touch()
        return out

    async def read_category_for_query(self, category: str, query: str) -> list[MemoryItem]:
        """Complete a category within the requested scope, rather than inject it wholesale."""
        out=index_for(self).category(query,category)
        out.sort(key=lambda item:(-(item.importance or 0),item.id))
        return out

    async def read_by_category(self, category: str, limit: int | None = 40) -> list[MemoryItem]:
        """按档案类别整类拉取（列举类问题的广度召回），重要度优先。"""
        items = [it for it in self._items if not it.metadata.get('merged_into') and (it.category or "other") == category]
        items.sort(key=lambda it: -(it.importance or 0))
        out = items[:limit]
        for it in out:
            it.touch()
        return out

    async def _read_vector(self, vec: list[float], top_k: int) -> list[MemoryItem]:
        id_to_item = {it.vector_id: it for it in self._items if it.vector_id is not None and not it.metadata.get('merged_into')}
        results = vector_store.search(vec, top_k=top_k, allowed_rows=id_to_item)
        if not results:
            return []
        max_s = max((s for _i, s, _v in results), default=1.0) or 1.0
        ranked: list[tuple[float, MemoryItem]] = []
        for _id, score, vid in results:
            it = id_to_item.get(vid)
            if it is not None and it.id == _id:
                norm = (score / max_s) if max_s else 0.0
                combined = 0.85 * norm + 0.15 * (it.importance or 0.0)
                ranked.append((combined, it))
        ranked.sort(key=lambda x: -x[0])
        out = [it for _, it in ranked[:top_k]]
        for it in out:
            it.touch()
        return out

    def _read_keyword(self, query: str, top_k: int) -> list[MemoryItem]:
        """Indexed BM25 fallback with the same evidence and rejection checks."""
        out=index_for(self).rank(query,limit=top_k) if top_k>0 else []
        for it in out:
            it.touch()
        return out

    async def list_all(self, include_archived=False) -> list[MemoryItem]:
        return [it for it in self._items if include_archived or not it.metadata.get('merged_into')]

    def resolve_id(self, item_id):
        by_id={it.id:it for it in self._items};seen=set()
        while item_id in by_id and by_id[item_id].metadata.get('merged_into') and item_id not in seen:
            seen.add(item_id);item_id=by_id[item_id].metadata['merged_into']
        return item_id

    async def delete(self, item_id: str) -> bool:
        before = len(self._items)
        item_id=self.resolve_id(item_id)
        self._items = [x for x in self._items if self.resolve_id(x.id) != item_id]
        if len(self._items) < before:
            self._persist()
            self._rebuild_vectors()
            return True
        return False

    async def clear(self) -> None:
        self._items.clear()
        self._persist()
        self._rebuild_vectors()
        await bus.publish({
            "type": "write",
            "memory_type": "semantic",
            "storage_tier": "long",
            "summary": "semantic cleared",
            "data": {},
        })

    def _rebuild_vectors(self) -> None:
        """删除后重建向量索引，消除孤儿行（个人规模毫秒级）。"""
        from ..persistence.vector_store import vector_store
        kept = {}
        for it in self._items:
            if it.vector_id is not None and vector_store.vectors is not None                     and 0 <= it.vector_id < len(vector_store.vectors):
                kept[it.vector_id] = vector_store.vectors[it.vector_id].tolist()
        if kept:
            new_ids = sorted(kept.keys())
            remap = {old: new for new, old in enumerate(new_ids)}
            vector_store.rebuild_with(kept)
            for it in self._items:
                if it.vector_id is not None:
                    it.vector_id = remap.get(it.vector_id)
            self._persist()
        else:
            vector_store.rebuild_with({})

    async def upsert_by_key(
        self,
        key: str,
        value: str,
        category: str = "info",
        source_id: Optional[str] = None,
    ) -> MemoryItem:
        """按 key upsert：同一字段（如姓名/电话）新值覆盖旧值 + 记版本历史。"""
        from .categories import resolve
        category = resolve(category) or 'other'
        for it in self._items:
            if it.metadata.get('merged_into'): continue
            if it.metadata.get("key") == key:
                versions = list(it.metadata.get("versions", []))
                versions.append({"value": it.text, "at": it.updated_at, "reason": "previous"})
                versions.append({"value": value, "at": now_ms(), "reason": "new"})
                it.metadata["versions"] = versions
                it.text = f"{key}: {value}"
                it.vector_id = None
                it.updated_at = now_ms()
                it.category = category
                score_item(it)
                it.touch()
                self._persist()
                await bus.publish({
                    "type": "write",
                    "memory_type": "semantic",
                    "storage_tier": "long",
                    "summary": f"upsert {key}",
                    "data": {"id": it.id, "key": key, "value": value},
                })
                return it
        new = MemoryItem(
            memory_type="semantic",
            storage_tier="long",
            text=f"{key}: {value}",
            category=category,
            metadata={
                "key": key,
                "versions": [{"value": value, "at": now_ms(), "reason": "initial"}],
            },
            source_id=source_id,
        )
        return await self.write(new)

    async def find_similar_existing(self, category: str, title: str) -> Optional[MemoryItem]:
        """去重匹配：同类别下与候选标题高度重合的已有条目。

        在归一化文本上做三级匹配（去空格/标点/大小写差异）：
          1. 完全相等
          2. 短串包含于长串（双方 ≥6 字）
          3. 字符 bigram 包含系数 ≥0.8（较短方的大部分 bigram 出现在较长方中）
        相似之外还要求「奖项级别 + 年份」兼容——防止把
        "省级三等奖"并进"全国二等奖"、"2022三好学生"并进"2023三好学生标兵"。
        """
        t = self._norm_title(title)
        if not t:
            return None
        for it in self._items:
            if it.metadata.get('merged_into'): continue
            if (it.category or "other") != category:
                continue
            ex = self._norm_title(it.metadata.get("title") or it.text or "")
            if not ex:
                continue
            similar = (
                ex == t
                or (len(t) >= 6 and len(ex) >= 6 and (t in ex or ex in t))
                or self._high_bigram_overlap(t, ex)
            )
            if similar and award_features_compatible(t, ex):
                return it
        # 第 4 级：embedding 语义相似度判重（≥0.92 且类别相同）
        dup = await self._semantic_duplicate(category, title)
        if dup:
            return dup
        return None

    async def _semantic_duplicate(self, category: str, title: str) -> Optional[MemoryItem]:
        """用 embedding 余弦相似度找同类别语义重复条目（阈值 0.92）。"""
        from ..llm.client import llm_client
        from ..persistence.vector_store import vector_store
        if not (title or "").strip():
            return None
        vec, _ = await llm_client.embed(title)
        if not vec or vector_store.vectors is None or len(vector_store.vectors) == 0:
            return None
        hits = vector_store.search(vec, top_k=3)
        if not hits:
            return None
        id_to_item = {it.id: it for it in self._items if not it.metadata.get('merged_into')}
        for _eid, score, vid in hits:
            it = id_to_item.get(_eid)
            if it is None or (it.category or "other") != category:
                continue
            if score >= 0.92:
                return it
        return None

    @staticmethod
    def _high_bigram_overlap(a: str, b: str) -> bool:
        g_a, g_b = SemanticMemory._bigrams(a), SemanticMemory._bigrams(b)
        shorter, longer = (g_a, g_b) if len(g_a) <= len(g_b) else (g_b, g_a)
        return bool(len(shorter) >= 5 and longer and len(shorter & longer) / len(shorter) >= 0.8)

    @staticmethod
    def _norm_title(s: str) -> str:
        """标题归一化：去空白/标点/分隔符，转小写。"""
        return re.sub(r"[\s，。,.!！?？、·（）()\[\]【】\-—_/|]+", "", (s or "").strip()).lower()

    @staticmethod
    def _bigrams(s: str) -> set[str]:
        return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) > 1 else {s}


# ---------------------------------------------------------------------------
# 奖项级别/年份特征：去重的保守性护栏（防"省三并国二"、"22并23"这类误伤）
# ---------------------------------------------------------------------------
_LEVEL_MAP = [
    (r"国家级|全国|国赛", "国家级"),
    (r"省级|(?<![级校院])省", "省级"),
    (r"校级|院级", "校级"),
    (r"特等", "特等"),
    (r"一等", "一等"),
    (r"二等", "二等"),
    (r"三等", "三等"),
    (r"金奖", "金奖"),
    (r"银奖", "银奖"),
    (r"铜奖", "铜奖"),
    (r"冠军", "冠军"),
    (r"亚军", "亚军"),
    (r"季军", "季军"),
    (r"励志", "励志"),
    (r"标兵", "标兵"),
    (r"优秀", "优秀"),
]


def award_features(s: str) -> tuple[set[str], tuple[str, ...]]:
    """提取奖项级别特征 + 出现的年份集合。

    级别特征只看标题**末尾 12 字**（奖项级别所在处）——避免比赛正式名里的
    "全国"（如"全国软件和信息技术专业人才大赛"）被误判为国家级奖项。
    年份则取整段（学年信息常在开头）。
    """
    s = s or ""
    tail = s[-12:]
    feats = {canon for pat, canon in _LEVEL_MAP if re.search(pat, tail)}
    years = tuple(sorted(set(re.findall(r"(?:19|20)\d{2}", s))))
    return feats, years


def award_features_compatible(a: str, b: str) -> bool:
    """两段标题的级别特征一致，且年份集合一致（一方无年份则放行）。"""
    fa, ya = award_features(a)
    fb, yb = award_features(b)
    if fa != fb:
        return False
    if ya and yb and ya != yb:
        return False
    return True


# 单例
from ..runtime_paths import ScopedProxy
semantic_memory = ScopedProxy(SemanticMemory)
