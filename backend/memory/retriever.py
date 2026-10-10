"""Retriever：跨三类检索 + 拼装 LLM prompt + 生成最终回答。

流程：recall（working 最近消息 / episodic 关键词 / semantic 向量或关键词）
      → build_messages → llm.chat → answer。
"""
from __future__ import annotations

import logging

from ..events.bus import bus
from ..llm.client import llm_client
from ..llm.prompts import ANSWER_PROMPT
from .episodic import episodic_memory
from .schema import MemoryItem
from .semantic import semantic_memory
from .working import working_memory


log = logging.getLogger(__name__)


# 类别提示词：问题里出现这些词 → 整类拉取该档案类别（列举类问题的广度召回）
CATEGORY_HINTS: list[tuple[str, tuple[str, ...]]] = [
    ("honor", ("荣誉", "获奖", "获得过", "拿过", "奖学金", "三好学生", "比赛", "竞赛",
               "奖项", "奖", "证书奖", "表彰", "优胜", "冠军", "金奖")),
    ("project", ("项目", "开发过", "做过什么", "做过哪些")),
    ("work", ("实习", "工作经历", "任职", "在职", "工作过")),
    ("skill", ("技能", "资格证", "等级证", "考过", "雅思", "托福", "四六级", "普通话")),
    ("preference", ("偏好", "喜欢什么", "习惯", "爱好")),
    ("info", ("教育", "学历", "学校", "专业", "毕业", "读研", "本科", "个人信", "籍贯", "联系方式")),
]

# 聚合类问题标志词：出现即加大召回广度
AGGREGATION_WORDS = ("哪些", "有什么", "所有", "全部", "列出", "列举", "盘点", "罗列",
                     "总结一下", "都有什么", "梳理", "汇总")


def _detect_hints(query: str) -> list[str]:
    q = query or ""
    return [cat for cat, kws in CATEGORY_HINTS if any(k in q for k in kws)]


def _is_aggregation(query: str) -> bool:
    q = query or ""
    return any(w in q for w in AGGREGATION_WORDS)


class Retriever:
    def __init__(self) -> None:
        self.working = working_memory
        self.episodic = episodic_memory
        self.semantic = semantic_memory

    async def recall(self, query: str, top_k: int = 4) -> dict[str, list[MemoryItem]]:
        """跨类检索。列举类/类别提示的问题自动加大广度并整类补全。"""
        result: dict[str, list[MemoryItem]] = {
            "working": [], "episodic": [], "semantic": [],
        }
        items = await self.working.read(query, top_k=8)
        result["working"] = items
        if items:
            await self._emit_class("working", items)

        # 广度策略：聚合问题或命中类别提示 → 加大 top_k 并整类拉取
        hinted = _detect_hints(query)
        broad = _is_aggregation(query) or bool(hinted)
        k = max(top_k, 14) if broad else top_k

        episodic_items = await self.episodic.read(query, top_k=top_k)
        result["episodic"] = episodic_items
        if episodic_items:
            await self._emit_class("episodic", episodic_items)

        semantic_items = await self.semantic.read(query, top_k=k)
        result["semantic"] = semantic_items
        if semantic_items:
            await self._emit_class("semantic", semantic_items)

        # 类别补全：把提示类别的全部档案并入（去重），保证"一条不落"
        seen = {it.id for it in semantic_items}
        extra: list[MemoryItem] = []
        for cat in hinted[:2]:
            for it in await self.semantic.read_by_category(cat, limit=40):
                if it.id not in seen:
                    seen.add(it.id)
                    extra.append(it)
        if extra:
            result["semantic"] = semantic_items + extra
            await bus.publish({
                "type": "retrieve",
                "memory_type": "semantic",
                "storage_tier": "long",
                "summary": f"SEMANTIC 类别补全 {','.join(hinted[:2])} → +{len(extra)} 条",
                "data": {"class": "semantic", "categories": hinted[:2], "count": len(extra)},
            })

        counts = {k2: len(v) for k2, v in result.items()}
        await bus.publish({
            "type": "retrieve",
            "memory_type": None,
            "storage_tier": None,
            "summary": f"recall W={counts['working']} E={counts['episodic']} S={counts['semantic']}"
                       + (" [broad]" if broad else ""),
            "data": {"query": query[:60], **counts, "broad": broad, "hinted": hinted},
        })
        return result

    async def _emit_class(self, cls: str, items: list[MemoryItem]) -> None:
        await bus.publish({
            "type": "retrieve",
            "memory_type": cls,
            "storage_tier": items[0].storage_tier if items else None,
            "summary": f"{cls.upper()} → {len(items)} hit" + ("s" if len(items) > 1 else ""),
            "data": {"class": cls, "count": len(items)},
        })

    async def build_messages(self, query: str, recall: dict[str, list[MemoryItem]],
                             broad: bool = False, hinted: list[str] | None = None) -> list[dict]:
        def lines(items: list[MemoryItem], label: str) -> str:
            if not items:
                return "（无）"
            out = []
            for it in items:
                # 档案条目带上类别 / 发生时间 / 附件文件名，方便 LLM 引用
                extra = ""
                if it.memory_type == "semantic":
                    bits = []
                    if it.category:
                        bits.append(it.category)
                    if it.event_time:
                        bits.append(f"时间:{it.event_time}")
                    if it.attachments:
                        bits.append("📎附件文件: " + "、".join(a.filename for a in it.attachments))
                    if bits:
                        extra = f" ({', '.join(bits)})"
                out.append(f"- [{label}] {it.text}{extra}")
            return "\n".join(out)

        semantic_block = lines(recall.get("semantic", []), "S")
        if broad and hinted:
            cats = "、".join(hinted)
            semantic_block += (
                f"\n\n（⚠️ 本次是列举类提问，命中类别：{cats}。上面已给出这些类别的全部档案条目，"
                f"回答时必须逐条完整列出，一条都不许省略，也不要自行筛选；"
                f"若某类一条都没有，才可以说记忆里没有记录。）"
            )

        system = ANSWER_PROMPT.format(
            working=lines(recall.get("working", []), "W"),
            episodic=lines(recall.get("episodic", []), "E"),
            semantic=semantic_block,
            question=query,
        )
        return [{"role": "system", "content": system}, {"role": "user", "content": query}]

    async def answer(self, query: str) -> dict:
        """检索 → 拼 prompt → 调 LLM → 返回。"""
        recall = await self.recall(query, top_k=4)
        broad = _is_aggregation(query)
        hinted = _detect_hints(query)

        messages = await self.build_messages(query, recall, broad=broad, hinted=hinted)
        prompt_chars = sum(len(m["content"]) for m in messages)
        await bus.publish({
            "type": "retrieve",
            "memory_type": None,
            "storage_tier": None,
            "summary": f"prompt built ({prompt_chars} chars, {len(messages)} msgs)",
            "data": {"stage": "build", "chars": prompt_chars, "n_msgs": len(messages)},
        })

        await bus.publish({
            "type": "llm.generate",
            "memory_type": None, "storage_tier": None,
            "summary": "calling LLM…",
            "data": {"stage": "start"},
        })

        try:
            ans = await llm_client.chat(messages, temperature=0.4, max_tokens=1024)
        except Exception as e:
            log.error("LLM call failed: %s", e)
            await bus.publish({
                "type": "error",
                "memory_type": None,
                "storage_tier": None,
                "summary": f"LLM call failed: {e}",
                "data": {"stage": "error"},
            })
            buf = []
            for label, items in recall.items():
                for it in items:
                    buf.append(f"[{label}] {it.text}")
            fallback = "\n".join(buf) if buf else "[LLM 调用失败，且无可用记忆]"
            return {"answer": fallback, "recall": recall, "error": str(e)}

        await bus.publish({
            "type": "llm.generate",
            "memory_type": None, "storage_tier": None,
            "summary": f"LLM ← {ans[:60]!r} (len={len(ans)})",
            "data": {"stage": "end", "answer_len": len(ans)},
        })
        return {"answer": ans, "recall": recall}


# 单例
retriever = Retriever()
