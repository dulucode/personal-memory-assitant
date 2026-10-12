"""独立的本地待办存储；不复用档案向量索引，状态以此文件为准。"""
from __future__ import annotations

import json
import os
import re
import threading
import uuid
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from .config import DATA_DIR
from .runtime_paths import account_id
from .memory.schema import Attachment, MAX_ATTACHMENTS


LOCAL_TZ = timezone(timedelta(hours=8))
Priority = Literal["low", "normal", "high"]
Repeat = Literal["none", "daily", "weekly", "monthly"]
Status = Literal["pending", "completed"]


def local_now() -> datetime:
    return datetime.now(LOCAL_TZ)


def clean_due(value: str | None) -> str | None:
    if value is None or not str(value).strip():
        return None
    raw = str(value).strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2})?", raw):
        raise ValueError("截止时间须为 YYYY-MM-DD 或 YYYY-MM-DDTHH:MM")
    try:
        datetime.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError("截止时间无效") from exc
    return raw


class TodoInput(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    notes: str = Field(default="", max_length=2000)
    due_at: str | None = None
    priority: Priority = "normal"
    repeat: Repeat = "none"
    attachments: list[Attachment] = Field(default_factory=list, max_length=MAX_ATTACHMENTS)

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("待办标题不能为空")
        return value

    @field_validator("due_at")
    @classmethod
    def due_is_local_iso(cls, value: str | None) -> str | None:
        return clean_due(value)

    @model_validator(mode="after")
    def repeat_needs_due(self):
        if self.repeat != "none" and not self.due_at:
            raise ValueError("重复待办需要截止时间")
        if len({a.file_id for a in self.attachments}) != len(self.attachments):
            raise ValueError("待办附件不能重复")
        return self


class TodoPatch(BaseModel):
    title: str | None = Field(default=None, max_length=180)
    notes: str | None = Field(default=None, max_length=2000)
    due_at: str | None = None
    priority: Priority | None = None
    repeat: Repeat | None = None
    attachments: list[Attachment] | None = Field(default=None, max_length=MAX_ATTACHMENTS)


class TodoBatch(BaseModel):
    items: list[TodoInput] = Field(min_length=1, max_length=12,
        description='按行动拆分的待办；累计次数目标作为一项，次数、范围、阶段期限及禁止事项写在notes，不生成重复任务')
    attach_current_files: bool = False

    @model_validator(mode='after')
    def distinct_titles(self):
        titles = [re.sub(r'\s+', '', item.title) for item in self.items]
        if len(set(titles)) != len(titles):
            raise ValueError('待办标题重复，请合并相同事项')
        return self


class TodoItem(TodoInput):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    status: Status = "pending"
    source: Literal["manual", "chat", "repeat"] = "manual"
    source_id: str | None = None
    series_id: str | None = None
    anchor_day: int | None = None
    memory_id: str | None = None
    created_at: int = Field(default_factory=lambda: int(local_now().timestamp() * 1000))
    updated_at: int = Field(default_factory=lambda: int(local_now().timestamp() * 1000))
    completed_at: int | None = None


def is_overdue(item: TodoItem, now: datetime | None = None) -> bool:
    if item.status != "pending" or not item.due_at:
        return False
    now = now or local_now()
    if "T" in item.due_at:
        due = datetime.fromisoformat(item.due_at).replace(tzinfo=LOCAL_TZ)
        return due < now
    return date.fromisoformat(item.due_at) < now.date()


def next_due(due_at: str, repeat: Repeat, today: date | None = None, anchor_day: int | None = None) -> str:
    """完成重复项后安排下次；跳过已过去的周期，月度保留原日数上限。"""
    today = today or local_now().date()
    base = date.fromisoformat(due_at[:10])
    suffix = due_at[10:]
    if repeat == "daily":
        step = max(1, (today - base).days // 1 + 1)
        target = base + timedelta(days=step)
    elif repeat == "weekly":
        step = max(1, (today - base).days // 7 + 1)
        target = base + timedelta(weeks=step)
    elif repeat == "monthly":
        # 每月按原日数推进；31 日落在短月时取当月最后一天。
        original_day = anchor_day or base.day
        months = 1
        while True:
            year = base.year + (base.month - 1 + months) // 12
            month = (base.month - 1 + months) % 12 + 1
            target = date(year, month, min(original_day, monthrange(year, month)[1]))
            if target > today:
                break
            months += 1
    else:
        raise ValueError("非重复待办没有下一次")
    return target.isoformat() + suffix


class TodoStore:
    def __init__(self, path: Path | None = None):
        if path is not None:
            self.path = path
        elif os.environ.get("PM_TODOS_PATH") and not account_id.get():
            self.path = Path(os.environ["PM_TODOS_PATH"])
        else:
            self.path = DATA_DIR / "todos.json"
        self.lock = threading.RLock()

    def _read(self) -> list[TodoItem]:
        if not self.path.exists():
            return []
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            raise ValueError("待办数据格式错误")
        return [TodoItem.model_validate(row) for row in raw]

    def _write(self, items: list[TodoItem]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump([it.model_dump() for it in items], handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, self.path)

    def list(self, status: str = "pending", q: str = "") -> list[TodoItem]:
        with self.lock:
            items = self._read()
        if status != "all":
            items = [it for it in items if it.status == status]
        if q.strip():
            needle = q.strip().casefold()
            items = [it for it in items if needle in (it.title + " " + it.notes + " " + " ".join(a.filename for a in it.attachments)).casefold()]
        pending = [it for it in items if it.status == "pending"]
        completed = [it for it in items if it.status == "completed"]
        pending.sort(key=lambda it: (
            it.due_at is None, it.due_at or "9999",
            {"high": 0, "normal": 1, "low": 2}[it.priority], -it.created_at,
        ))
        completed.sort(key=lambda it: -(it.completed_at or 0))
        items = pending + completed
        return items

    def get(self, item_id: str) -> TodoItem | None:
        with self.lock:
            return next((it for it in self._read() if it.id == item_id), None)

    def create(self, data: TodoInput, *, source: str = "manual", source_id: str | None = None) -> TodoItem:
        with self.lock:
            items = self._read()
            if source_id:
                existing = next((it for it in items if it.source_id == source_id), None)
                if existing:
                    return existing
            item = TodoItem(**data.model_dump(), source=source, source_id=source_id)
            item.series_id = item.id if item.repeat != "none" else None
            item.anchor_day = int(item.due_at[8:10]) if item.repeat == "monthly" and item.due_at else None
            items.append(item)
            self._write(items)
            return item

    def create_many(self, data: list[TodoInput], *, source: str = 'manual', source_id: str) -> list[TodoItem]:
        """Validate the whole batch, commit once, and reuse ids on approval retries."""
        batch = TodoBatch(items=data)
        with self.lock:
            items = self._read()
            results = []
            changed = False
            for index, value in enumerate(batch.items):
                key = f'{source_id}:{index}'
                item = next((it for it in items if it.source_id == key), None)
                if item is None:
                    item = TodoItem(**value.model_dump(), source=source, source_id=key)
                    item.series_id = item.id if item.repeat != 'none' else None
                    item.anchor_day = int(item.due_at[8:10]) if item.repeat == 'monthly' and item.due_at else None
                    items.append(item)
                    changed = True
                results.append(item)
            if changed:
                self._write(items)
            return results

    def update(self, item_id: str, patch: TodoPatch) -> TodoItem | None:
        with self.lock:
            items = self._read()
            for index, item in enumerate(items):
                if item.id != item_id:
                    continue
                values = item.model_dump()
                values.update(patch.model_dump(exclude_unset=True))
                values["updated_at"] = int(local_now().timestamp() * 1000)
                updated = TodoItem.model_validate(values)
                if updated.repeat != "none" and not updated.series_id:
                    updated.series_id = updated.id
                if updated.repeat == "monthly" and (item.repeat != "monthly" or updated.due_at != item.due_at):
                    updated.anchor_day = int(updated.due_at[8:10])
                elif updated.repeat != "monthly":
                    updated.anchor_day = None
                items[index] = updated
                self._write(items)
                return updated
        return None

    def link_memory(self, item_id: str, memory_id: str) -> TodoItem | None:
        """记录与聊天创建的档案条目的关联，不开放给普通 PATCH。"""
        with self.lock:
            items = self._read()
            for item in items:
                if item.id == item_id:
                    item.memory_id = memory_id
                    item.updated_at = int(local_now().timestamp() * 1000)
                    self._write(items)
                    return item
        return None

    def complete(self, item_id: str) -> tuple[TodoItem, TodoItem | None] | None:
        with self.lock:
            items = self._read()
            item = next((it for it in items if it.id == item_id), None)
            if not item:
                return None
            if item.status == "completed":
                return item, next((it for it in items if it.source_id == item.id), None)
            stamp = int(local_now().timestamp() * 1000)
            item.status = "completed"
            item.completed_at = stamp
            item.updated_at = stamp
            following = None
            if item.repeat != "none" and item.due_at:
                following = TodoItem(
                    title=item.title, notes=item.notes,
                    due_at=next_due(item.due_at, item.repeat, anchor_day=item.anchor_day),
                    priority=item.priority, repeat=item.repeat,
                    attachments=item.attachments,
                    source="repeat", source_id=item.id, series_id=item.series_id or item.id,
                    anchor_day=item.anchor_day,
                )
                items.append(following)
            self._write(items)
            return item, following

    def delete(self, item_id: str) -> bool:
        with self.lock:
            items = self._read()
            kept = [it for it in items if it.id != item_id]
            if len(kept) == len(items):
                return False
            self._write(kept)
            return True


from .runtime_paths import ScopedProxy
todo_store = ScopedProxy(TodoStore)
