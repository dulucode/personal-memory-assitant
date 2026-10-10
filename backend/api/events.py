"""/api/events SSE 长连接端点。

详见 CLAUDE.md §6 / §7。
"""
from __future__ import annotations

import asyncio
import json
import logging

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from ..events.bus import bus


log = logging.getLogger(__name__)
router = APIRouter()


@router.get("/events")
async def events():
    """SSE 长连接：前端 new EventSource('/api/events') 订阅。"""
    queue = bus.subscribe()

    async def event_generator():
        # 连接建立立刻发 hello（时间戳交给 bus 自动填）
        hello = {
            "type": "system.info",
            "memory_type": None,
            "storage_tier": None,
            "summary": "SSE connected",
            "data": {},
        }
        await bus.publish(hello)
        first = await queue.get()
        yield f"data: {json.dumps(first, ensure_ascii=False)}\n\n"
        try:
            while True:
                # 等下一条事件
                event = await queue.get()
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                if event.get("type") == "account.revoked":
                    break
        except asyncio.CancelledError:
            bus.unsubscribe(queue)
            log.info("SSE client disconnected")
            raise
        finally:
            bus.unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # 关掉 nginx 缓冲
            "Connection": "keep-alive",
        },
    )
