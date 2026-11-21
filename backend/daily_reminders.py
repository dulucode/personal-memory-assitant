"""Account-scoped daily agenda and explicit acknowledgements (China time).

Reading an agenda never completes or reschedules a todo. Repeated occurrences
are projections for display; TodoStore remains the source of completion state.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
from calendar import monthrange
from datetime import date, timedelta
from pathlib import Path

from .runtime_paths import DATA_DIR, ScopedProxy, account_id
from .todos import local_now, todo_store
from .todo_windows import todo_window


class ReminderConflict(ValueError):
    pass


def occurs_on(item, target: date) -> bool:
    base=date.fromisoformat(item.due_at[:10])
    if target<base:return False
    if item.repeat=='daily':return True
    if item.repeat=='weekly':return (target-base).days%7==0
    if item.repeat=='monthly':
        return target.day==min(item.anchor_day or base.day,monthrange(target.year,target.month)[1])
    return target==base


def agenda(items, today: date):
    tomorrow=today+timedelta(days=1)
    groups={'due_today':[],'due_tomorrow':[],'overdue':[],'undated':[]}
    def record(item, occurrence=None, window=None, reason=None):
        due=item.due_at
        if occurrence:due=occurrence.isoformat()+due[10:]
        result = dict(id=item.id,title=item.title,notes=item.notes,due_at=due,
                    priority=item.priority,repeat=item.repeat,
                    attachments=len(item.attachments),projected=bool(occurrence and due!=item.due_at))
        if window:result.update(starts_at=window[0],reminder_reason=reason)
        return result
    for item in items:
        if item.status!='pending':continue
        if not item.due_at:
            groups['undated'].append(record(item));continue
        base=date.fromisoformat(item.due_at[:10])
        if base<today:groups['overdue'].append(record(item))
        window=todo_window(item)
        if window:
            start=date.fromisoformat(window[0][:10])
            if start<=today<=base:
                reason='今日截止' if base==today else '今日开始' if start==today else '进行中'
                groups['due_today'].append(record(item,window=window,reason=reason))
            if start==tomorrow or base==tomorrow:
                groups['due_tomorrow'].append(record(item,window=window,reason='明日开始' if start==tomorrow else '明日截止'))
            continue
        for target,key in ((today,'due_today'),(tomorrow,'due_tomorrow')):
            if occurs_on(item,target):groups[key].append(record(item,target))
    priority={'high':0,'normal':1,'low':2}
    for rows in groups.values():rows.sort(key=lambda r:(r['due_at'] or '',priority[r['priority']],r['id']))
    return dict(date=today.isoformat(),tomorrow=tomorrow.isoformat(),timezone='Asia/Shanghai',
                **groups,total=sum(map(len,groups.values())))


class DailyReminderStore:
    def __init__(self,path: Path|None=None,store=None):
        self.path=path or DATA_DIR/'daily-reminder.json'
        self.todos=store if store is not None else todo_store
        self.lock=threading.RLock()

    def _state(self):
        if not self.path.exists():return {}
        value=json.loads(self.path.read_text(encoding='utf-8'))
        if not isinstance(value,dict):raise ValueError('每日提醒确认记录格式错误')
        return value

    def snapshot(self, today: date|None=None):
        with self.lock:
            data=agenda(self.todos.list('pending'),today or local_now().date())
            raw=json.dumps([account_id.get(),data],ensure_ascii=False,sort_keys=True,separators=(',',':'))
            review_id=hashlib.sha256(raw.encode('utf-8')).hexdigest()
            acknowledged=self._state().get('acknowledged_day')==data['date']
            return {**data,'review_id':review_id,'acknowledged':acknowledged,'required':not acknowledged}

    def acknowledge(self,day:str,review_id:str):
        with self.lock, self.todos.lock:
            current=self.snapshot()
            # A stale page must not acknowledge tomorrow or an edited agenda.
            if day!=current['date'] or review_id!=current['review_id']:
                raise ReminderConflict('日期或待办内容已更新，请重新查看后确认')
            if not current['acknowledged']:
                value=dict(version=1,acknowledged_day=day,review_id=review_id,
                           acknowledged_at=local_now().isoformat(timespec='seconds'))
                self.path.parent.mkdir(parents=True,exist_ok=True)
                tmp=self.path.with_suffix('.json.tmp')
                try:
                    with tmp.open('w',encoding='utf-8') as handle:
                        json.dump(value,handle,ensure_ascii=False,indent=2)
                        handle.flush();os.fsync(handle.fileno())
                    os.replace(tmp,self.path)
                finally:tmp.unlink(missing_ok=True)
            return {**current,'acknowledged':True,'required':False}


daily_reminders=ScopedProxy(DailyReminderStore)
