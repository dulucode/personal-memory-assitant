"""待办事项独立 API。"""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query

from .attachments import canonicalize_attachments
from ..memory import semantic_memory
from ..todo_memory import cleanup_unreferenced_files, sync_todo_memory
from ..todos import TodoInput, TodoPatch, is_overdue, todo_store
from ..daily_reminders import daily_reminders, ReminderConflict
from pydantic import BaseModel, Field


router = APIRouter()
log = logging.getLogger(__name__)


@router.get("/todos")
def list_todos(status: str = Query("pending", pattern="^(pending|completed|all)$"), q: str = ""):
    items = todo_store.list(status, q)
    return [{**it.model_dump(), "overdue": is_overdue(it)} for it in items]


@router.get("/todos/stats")
def todo_stats():
    items = todo_store.list("all")
    return {
        "pending": sum(it.status == "pending" for it in items),
        "completed": sum(it.status == "completed" for it in items),
        "overdue": sum(is_overdue(it) for it in items),
    }


@router.post("/todos", status_code=201)
def create_todo(data: TodoInput):
    try:
        data.attachments = canonicalize_attachments(data.attachments)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return todo_store.create(data).model_dump()


@router.patch("/todos/{item_id}")
async def update_todo(item_id: str, patch: TodoPatch):
    before = todo_store.get(item_id)
    if before is None:
        raise HTTPException(404, "待办不存在")
    try:
        if "attachments" in patch.model_fields_set:
            patch.attachments = canonicalize_attachments(patch.attachments or [])
        item = todo_store.update(item_id, patch)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if not item:
        raise HTTPException(404, "待办不存在")
    try:
        await sync_todo_memory(item)
        removed = [a for a in before.attachments if a.file_id not in {x.file_id for x in item.attachments}]
        await cleanup_unreferenced_files(removed)
    except Exception as exc:
        log.warning("todo memory sync skipped for %s: %s", item.id, exc)
    return item.model_dump()


@router.post("/todos/{item_id}/complete")
def complete_todo(item_id: str):
    result = todo_store.complete(item_id)
    if not result:
        raise HTTPException(404, "待办不存在")
    completed, following = result
    return {
        "completed": completed.model_dump(),
        "next": following.model_dump() if following else None,
    }


@router.delete("/todos/{item_id}")
async def delete_todo(item_id: str):
    item = todo_store.get(item_id)
    if item is None:
        raise HTTPException(404, "待办不存在")
    related_attachments = list(item.attachments)
    if item.memory_id:
        memory = next((m for m in await semantic_memory.list_all() if m.id == item.memory_id), None)
        if memory:
            related_attachments.extend(memory.attachments)
        await semantic_memory.delete(item.memory_id)
    if not todo_store.delete(item_id):
        raise HTTPException(404, "待办不存在")
    await cleanup_unreferenced_files(related_attachments)
    return {"deleted": True}


@router.get("/todos/reminders")
async def todo_reminders():
    """完整每日提醒；读取不代表用户已经查看。"""
    data=daily_reminders.snapshot()
    _sync_desktop()
    return data


def _sync_desktop():
    from .. import desktop
    if desktop.controller:
        desktop.controller.refresh_daily_reminders()


class ReminderAcknowledgement(BaseModel):
    day: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    review_id: str = Field(pattern=r'^[0-9a-f]{64}$')


@router.post('/todos/reminders/acknowledge')
def acknowledge_reminders(req:ReminderAcknowledgement):
    try:
        data=daily_reminders.acknowledge(req.day,req.review_id)
    except ReminderConflict as exc:
        raise HTTPException(409,str(exc)) from exc
    _sync_desktop()
    return data
