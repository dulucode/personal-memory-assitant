"""Summarizer：working → episodic 摘要 + semantic 档案抽取。

两条触发路径：
- run()        ：working 容量溢出时 evict + 摘要
- consolidate()：每轮对话后增量固化——新内容即时抽取（事实 upsert → semantic，
                荣誉/项目/经历 → 新档案条目），累积满阈值写情景摘要（→ episodic）。

抽取结果分两类（EXTRACT_MEMORY_PROMPT）：
- fact    ：可更新字段（姓名/职业/偏好），按 key upsert，新值覆盖旧值并记版本
- archive ：荣誉/项目/工作/技能，独立成条，只增不改，带 title/event_time/tags，
            入库前做同类别标题轻量去重
"""
from __future__ import annotations

import json
import logging
import re
from typing import Optional

from ..config import config
from ..events.bus import bus
from ..llm.client import llm_client
from ..llm.prompts import EXTRACT_MEMORY_PROMPT, SUMMARIZE_PROMPT
from .episodic import episodic_memory
from .schema import MemoryItem
from .semantic import semantic_memory
from .working import working_memory


log = logging.getLogger(__name__)


class Summarizer:
    """封装「working 摘要 → episodic 写入 → semantic 抽取」流程。"""

    def __init__(self) -> None:
        self.working = working_memory
        self.episodic = episodic_memory
        self.semantic = semantic_memory
        # 增量游标：已抽取事实 / 已写情景 的 working 条目数
        self._fact_cursor = 0
        self._episode_cursor = 0
        self._load_cursors()

    def _load_cursors(self):
        from ..runtime_paths import DATA_DIR, account_id
        if not account_id.get():
            return
        try:
            saved = json.loads((DATA_DIR / 'working-cursors.json').read_text(encoding='utf-8'))
            ids = [item.id for item in self.working._items]
            if ids[:len(saved['ids'])] == saved['ids']:
                self._fact_cursor = min(len(ids), int(saved['fact']))
                self._episode_cursor = min(len(ids), int(saved['episode']))
        except (OSError, ValueError, TypeError, KeyError):
            pass

    def _save_cursors(self):
        from ..runtime_paths import DATA_DIR, account_id
        if account_id.get():
            path = DATA_DIR / 'working-cursors.json'
            tmp = path.with_suffix('.json.tmp')
            tmp.write_text(json.dumps({'ids':[item.id for item in self.working._items],
                'fact':self._fact_cursor,'episode':self._episode_cursor}), encoding='utf-8')
            tmp.replace(path)

    @property
    def promotion_threshold(self) -> int:
        return int(config.settings.get("memory", {}).get("promotion_threshold", 3))

    # ------------------------------------------------------------------ #
    # 触发判断（溢出路径）
    # ------------------------------------------------------------------ #
    async def maybe_run(self) -> bool:
        if self.working.needs_summarize():
            await self.run()
            return True
        return False

    # ------------------------------------------------------------------ #
    # 复用工具
    # ------------------------------------------------------------------ #
    @staticmethod
    def _conv_text(items: list[MemoryItem]) -> str:
        return "\n".join(f"{it.metadata.get('role', 'user')}: {it.text}" for it in items)

    async def _summarize(self, conv_text: str) -> str:
        try:
            summary = await llm_client.chat(
                [{"role": "user", "content": SUMMARIZE_PROMPT.format(conversation=conv_text)}],
                temperature=0.2, max_tokens=500,
            )
            return summary.strip()
        except Exception as e:
            log.warning("summarize failed: %s, using fallback", e)
            return "[fallback] " + conv_text[:200]

    async def _extract_memories(self, text: str, source_id: Optional[str] = None) -> dict:
        """从文本抽取记忆写入 semantic。返回 {facts: n, archive: n}。best-effort。"""
        stats = {"facts": 0, "archive": 0}
        try:
            raw = await llm_client.chat(
                [{"role": "user", "content": EXTRACT_MEMORY_PROMPT.format(text=text)}],
                temperature=0.1, max_tokens=600,
            )
            m = re.search(r"\[.*\]", raw, re.S)
            if not m:
                return stats
            entries = json.loads(m.group(0))
            for f in entries:
                if not isinstance(f, dict):
                    continue
                kind = f.get("kind", "fact")
                if kind == "fact":
                    key, value = f.get("key"), f.get("value")
                    cat = f.get("category", "info")
                    if key and value:
                        await self.semantic.upsert_by_key(
                            key=key, value=value, category=cat, source_id=source_id
                        )
                        stats["facts"] += 1
                elif kind == "archive":
                    category = f.get("category", "other")
                    title = (f.get("title") or "").strip()
                    body = (f.get("text") or "").strip()
                    if not body:
                        continue
                    # 轻量去重：同类别已有高度相似标题就跳过
                    dup = await self.semantic.find_similar_existing(category, title or body)
                    if dup:
                        continue
                    item = MemoryItem(
                        memory_type="semantic",
                        storage_tier="long",
                        text=body,
                        category=category if category in (
                            "info", "honor", "project", "work", "skill", "preference", "other",
                        ) else "other",
                        tags=[str(t) for t in (f.get("tags") or []) if str(t).strip()][:6],
                        event_time=(f.get("event_time") or "").strip() or None,
                        metadata={"title": title, "source": "chat"},
                        source_id=source_id,
                    )
                    await self.semantic.write(item)
                    stats["archive"] += 1
            return stats
        except Exception as e:
            log.info("extract memories skipped: %s", e)
            return stats

    async def _write_episode(
        self, items: list[MemoryItem], conv_text: str, metadata: dict
    ) -> Optional[MemoryItem]:
        """摘要一段对话并写入 episodic(中期) + 发事件。"""
        summary = await self._summarize(conv_text)
        ep = MemoryItem(
            memory_type="episodic",
            storage_tier="mid",
            text=conv_text[:1000],
            summary=summary,
            source_id=items[0].id if items else None,
            metadata=metadata,
        )
        await self.episodic.write(ep)
        await bus.publish({
            "type": "summarize",
            "memory_type": "episodic",
            "storage_tier": "mid",
            "summary": f"summarized {len(items)} → 1 episodic",
            "data": {"id": ep.id, "count": len(items)},
        })
        return ep

    def _resync_cursors(self) -> None:
        """working 被清空/缩短（reset、evict）时，游标回退到合法范围。"""
        n = len(self.working._items)
        if self._fact_cursor > n:
            self._fact_cursor = 0
        if self._episode_cursor > n:
            self._episode_cursor = 0

    def skip_current(self) -> None:
        """待办专用对话已由待办模块处理，不再作为档案事实重复抽取。"""
        self._fact_cursor = len(self.working._items)
        self._episode_cursor = len(self.working._items)
        self._save_cursors()

    # ------------------------------------------------------------------ #
    # 路径一：容量溢出 → evict + 摘要 + 抽取
    # ------------------------------------------------------------------ #
    async def run(self) -> Optional[MemoryItem]:
        evict_n = self.working.overflow_count()
        if evict_n <= 0:
            return None
        evicted = await self.working.evict(evict_n)
        if not evicted:
            return None
        conv_text = self._conv_text(evicted)
        ep = await self._write_episode(evicted, conv_text, {
            "evicted_ids": [it.id for it in evicted],
            "evicted_count": len(evicted),
            "importance": 0.7,
        })
        if ep and ep.summary:
            await self._extract_memories(ep.summary, source_id=ep.id)
        self._resync_cursors()
        return ep

    # ------------------------------------------------------------------ #
    # 路径二：每轮对话增量固化
    # ------------------------------------------------------------------ #
    async def consolidate(self) -> dict:
        """每轮对话后调用：
        - 有新内容 → 即时抽取（说出即记住；fact 幂等 upsert，archive 去重新建）
        - 累积满 promotion_threshold 条 → 写一条情景摘要到 episodic
        不 evict working，保留上下文窗口；与溢出路径 run() 互补。
        """
        items = await self.working.list_all()
        n = len(items)
        self._resync_cursors()
        result = {"consolidated": False, "facts": 0, "archive": 0, "episodic": False}

        # 1) 记忆抽取：仅对未抽取过的新内容
        fact_items = items[self._fact_cursor:]
        if fact_items:
            stats = await self._extract_memories(self._conv_text(fact_items))
            result["facts"] = stats["facts"]
            result["archive"] = stats["archive"]
            self._fact_cursor = n
            if stats["facts"] or stats["archive"]:
                result["consolidated"] = True

        # 2) 情景摘要：累积满阈值才写，避免每轮刷屏
        ep_items = items[self._episode_cursor:]
        if len(ep_items) >= self.promotion_threshold:
            ep = await self._write_episode(ep_items, self._conv_text(ep_items), {
                "consolidate": True,
                "importance": 0.6,
                "count": len(ep_items),
            })
            if ep:
                result["episodic"] = True
                result["consolidated"] = True
            self._episode_cursor = n

        self._save_cursors()
        return result


# 单例
from ..runtime_paths import ScopedProxy
summarizer = ScopedProxy(Summarizer)
