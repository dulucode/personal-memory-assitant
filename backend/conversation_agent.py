"""Unified conversation planner, existing app tools and explicitly selected local Skills."""
from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from . import job_agent as jobs, skills
from .accounts import track_task
from .llm.client import llm_client
from .llm.prompts import CONVERSATION_AGENT_PROMPT
from .memory import semantic_memory, working_memory, summarizer
from .memory.schema import Attachment, MAX_ATTACHMENTS, MemoryItem,now_ms
from .resumegen import parse_json
from .runtime_paths import DATA_DIR
from .todos import TodoBatch, TodoInput, local_now, todo_store
from .news_chat import NewsQuery, query_news
from .config import config
from .tool_registry import ToolRegistry, ToolSpec, EmptyInput, ReplyInput
from . import general_tools, agent_safety


class AgentInput(BaseModel):
    text: str = Field(min_length=1, max_length=16000)
    skill: str = Field(default='', max_length=64)
    permission: Literal['approval', 'full'] = 'approval'
    attachments: list[Attachment] = Field(default_factory=list, max_length=MAX_ATTACHMENTS)


class Decision(BaseModel):
    tool: str
    reason: str = Field(min_length=1, max_length=300)
    arguments: dict[str, Any] = Field(default_factory=dict)
    message: str = Field(default='', max_length=5000)

    @field_validator('tool')
    @classmethod
    def registered_tool(cls, value):
        if not TOOLS.get(value).discoverable:
            raise ValueError('该工具只可通过内容确认流程调用')
        return value


class Query(BaseModel):
    query: str = Field(min_length=1, max_length=300)


class ItemId(BaseModel):
    item_id: str = Field(min_length=1, max_length=100)


class MemoryEdit(ItemId):
    text: str = Field(min_length=1, max_length=6000)
    title: str | None = Field(default=None, max_length=100)


class TodoEdit(ItemId):
    title: str | None = Field(default=None, min_length=1, max_length=180)
    notes: str | None = Field(default=None, max_length=2000)
    due_at: str | None = None
    priority: Literal['normal','high','low'] | None = None
    repeat: Literal['none','daily','weekly','monthly'] | None = None


class AttachmentRead(BaseModel):
    file_id: str = Field(min_length=8, max_length=32)
    offset: int = Field(default=0, ge=0)


class MemoryWrite(BaseModel):
    text: str = Field(min_length=1, max_length=6000)
    title: str = Field(default='', max_length=100)
    category: Literal['info','project','work','skill','honor','other'] = 'other'
    attach_current_files: bool = False


class TodoCreate(TodoInput):
    attach_current_files: bool = False


class ResumeInput(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    jd: str = Field(default='', max_length=16000)
    direction: Literal['ai-app','algorithm'] = 'ai-app'
    research: bool = False


class ExportInput(BaseModel):
    resume_id: str = Field(min_length=1, max_length=100)
    format: Literal['docx','pdf'] = 'docx'


class PptInput(BaseModel):
    title: str = Field(min_length=1, max_length=60)
    query: str = Field(default='', max_length=300)
    scenario: Literal['literature','progress','conference','general','defense'] = 'progress'
    page_target: Literal['short','medium','long'] = 'short'
    upload_id: str = Field(default='', max_length=100)


class SkillFile(BaseModel):
    path: str = Field(min_length=1, max_length=300)


class ScriptInput(SkillFile):
    args: list[str] = Field(default_factory=list, max_length=20)
    timeout: int = Field(default=120, ge=1, le=300)


class SkillSave(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    instructions: str = Field(min_length=1, max_length=30000)
    files: dict[str,str] = Field(default_factory=dict)


def native_tools():
    """Use the same validated registry for native model calls and local execution."""
    return TOOLS.native_tools()


def artifact_dir(task):
    if not re.fullmatch(r'[a-f0-9]{32}', task['id']):
        raise ValueError('任务标识无效')
    return DATA_DIR / 'agents' / 'artifacts' / task['id']


def snapshot_dir(task):
    return artifact_dir(task) / 'skill'


def validate_decision(task, decision):
    args = TOOLS.validate(decision.tool,decision.arguments)
    if decision.tool == 'update_todo':
        args = TodoEdit.model_validate(decision.arguments).model_dump(exclude_unset=True)
        current = todo_store.get(args['item_id'])
        if current is None:
            raise ValueError('待办不存在，请先查询当前待办')
        TodoInput.model_validate({**current.model_dump(), **args})
    if decision.tool in ('read_skill_file','run_script'):
        if not task['input']['skill']:
            raise ValueError('请通过 / 选择一个技能')
        file = skills.safe_path(snapshot_dir(task),args['path'])
        if not file.is_file() or file.stat().st_size > skills.MAX_FILE:
            raise ValueError('所选技能文件不存在或过大')
        if decision.tool == 'run_script' and file.suffix.lower() not in ('.py','.js','.ps1'):
            raise ValueError('只支持所选 Skill 的 Python、Node.js 和 PowerShell 脚本')
        if decision.tool == 'run_script' and any(len(a) > 2000 or '\x00' in a for a in args['args']):
            raise ValueError('脚本参数无效或过长')
    if decision.tool == 'save_skill':
        skills.directory(args['name'])
        raw = {'SKILL.md': args['instructions'].encode(), **{k:v.encode() for k,v in args['files'].items()}}
        if 'SKILL.md' in args['files'] or len(raw)>200 or sum(map(len,raw.values()))>skills.MAX_PACKAGE:
            raise ValueError('技能包内容过大或重复')
        for key,value in raw.items():
            skills.safe_path(skills.directory(args['name']),key)
            if len(value)>skills.MAX_FILE:
                raise ValueError('技能文件超过1MB')
        skills.describe(args['name'],raw)
    return args


def observation(task, tool, value):
    task['observations'].append({'tool':tool,'result':value})
    task['observations'] = task['observations'][-20:]
    jobs.event(task,tool,'工具完成：' + tool)


def close_tool_call(task, result):
    call=task.pop('open_tool_call',None)
    if call:
        task.setdefault('model_messages',[]).append({'role':'tool','tool_call_id':call['id'],
            'content':model_result(result)})
        # Keep complete assistant/tool pairs; older results remain in the task record.
        task['model_messages']=task['model_messages'][-24:]


def model_result(result):
    text=json.dumps(result,ensure_ascii=False)
    if len(text)>16000:
        return json.dumps({'preview':text[:16000],'truncated':True,
                           'note':'完整结果保存在任务记录；按需缩小查询或分段读取附件'},ensure_ascii=False)
    return text


def safe_error(exc):
    import httpx
    from fastapi import HTTPException
    from .config import config
    if isinstance(exc,httpx.HTTPStatusError):
        detail=f'模型服务返回 HTTP {exc.response.status_code}'
    elif isinstance(exc,httpx.TimeoutException):
        detail='模型请求超时，可检查网络后继续'
    elif isinstance(exc,httpx.RequestError):
        detail='无法连接模型服务，请检查模型设置和网络'
    elif isinstance(exc,HTTPException):
        detail=str(exc.detail)[:300]
    elif isinstance(exc,(ValueError,RuntimeError)):
        from pydantic import ValidationError
        detail='参数不符合工具 schema，请检查字段和类型' if isinstance(exc,ValidationError) else str(exc)[:300]
    else:
        detail='工具执行异常，请检查当前资源或更换方案；写入可能部分完成，应先查询确认，避免重复操作'
    for cfg in (config.get_llm_cfg(),config.get_embed_cfg(),config.get_image_gen_cfg(),config.get_vision_cfg()):
        if cfg.get('api_key'):
            detail=detail.replace(cfg['api_key'],'[已隐藏密钥]')
    return detail


async def perform(store, task, tool, args):
    """Every actual result, including errors, returns to the planner as observation."""
    task['phase']='acting'
    store.save(task)
    try:
        result=await execute(task,tool,args)
        if tool in ('read_attachment','parse_document') and args.get('file_id') and isinstance(result,dict) and result.get('text'):
            from .memory.knowledge import add_source
            identity=f'attachment:{args["file_id"]}:{args.get("offset",0)}'
            name=next((a['filename'] for a in task['input'].get('attachments',[]) if a['file_id']==args['file_id']),args['file_id'])
            add_source(task,identity,result['text'],kind='attachment',file_id=args['file_id'],filename=name,recorded_at=now_ms())
            result['memory_source_id']=identity
    except Exception as exc:
        result={'error':safe_error(exc),'may_have_written':TOOLS.get(tool).permission!='read',
                'guidance':'先检查结果再调整方案；不得盲目重复写入'}
        jobs.event(task,'tool.error',result['error'],reason=tool)
    observation(task,tool,result)
    close_tool_call(task,result)
    task['phase']='observing' if task['status']=='running' else task['status']
    store.save(task)
    return result


async def remember_message(task, role, text, attachments=None):
    saved=await working_memory.write(MemoryItem(memory_type='working',storage_tier='short',text=text,
        attachments=attachments or [],metadata={'role':role,'agent_task_id':task['id']}))
    if role=='user':
        from .memory.knowledge import add_source
        add_source(task,saved.id,text,kind='user_message',recorded_at=saved.created_at)
    # Agent planning/results are conversational context, not verified personal facts.
    await working_memory.evict(working_memory.overflow_count())
    summarizer.skip_current()


async def terminate(process):
    if process.returncode is not None:
        return
    if os.name == 'nt':
        cleanup = await asyncio.create_subprocess_exec('taskkill','/PID',str(process.pid),'/T','/F',
                    stdout=asyncio.subprocess.DEVNULL,stderr=asyncio.subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW)
        await cleanup.wait()
    else:
        import signal
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    if process.returncode is None:
        process.kill()
    await process.wait()


async def run_script(task, args):
    file = skills.safe_path(snapshot_dir(task),args['path'])
    node = Path(getattr(sys, '_MEIPASS', '')) / 'tools' / 'node' / 'node.exe'
    executable = sys.executable if file.suffix.lower()=='.py' else (str(node) if getattr(sys, 'frozen', False) and node.is_file() else shutil.which('node')) if file.suffix.lower()=='.js' else (shutil.which('pwsh') or shutil.which('powershell'))
    if not executable:
        raise ValueError('本机尚未安装该脚本需要的运行时')
    command = [executable]
    if file.suffix.lower()=='.ps1':
        command += ['-NoProfile','-NonInteractive','-File']
    workspace = artifact_dir(task)/'workspace'
    workspace.mkdir(parents=True,exist_ok=True)
    from .api.attachments import find_file, _safe_filename
    input_files=[]
    for item in task['input']['attachments']:
        source=find_file(item['file_id'])
        if not source or source.stat().st_size>20*1024*1024:
            raise ValueError('脚本附件不存在或超过20MB，请拆分文件后重试')
        target=workspace/'inputs'/(item['file_id']+'_'+_safe_filename(item['filename']))
        target.parent.mkdir(parents=True,exist_ok=True)
        await asyncio.to_thread(shutil.copyfile,source,target)
        input_files.append({'name':item['filename'],'path':str(target)})
    logfile = artifact_dir(task)/f'script-{len(task["events"])}.txt'
    if file.suffix.lower()=='.py' and getattr(sys, 'frozen', False):
        command += ['--run-skill-python', str(file), '--script-log', str(logfile), '--', *args['args']]
    else:
        command += [str(file), *args['args']]
    environment = {k:v for k,v in os.environ.items() if not any(part in k.upper() for part in ('API_KEY','TOKEN','PASSWORD','SECRET'))}
    environment.update(PSNMORY_WORKSPACE=str(workspace),PSNMORY_SKILL_DIR=str(snapshot_dir(task)),
                       PSNMORY_INPUT_FILES=json.dumps(input_files,ensure_ascii=False))
    options = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {'start_new_session':True}
    with logfile.open('wb') as output:
        process = await asyncio.create_subprocess_exec(*command,cwd=workspace,env=environment,
                        stdout=output,stderr=output,**options)
        waiter=asyncio.create_task(process.wait())
        try:
            deadline = asyncio.get_running_loop().time()+args['timeout']
            while process.returncode is None:
                if asyncio.get_running_loop().time()>deadline or logfile.stat().st_size>1024*1024:
                    await terminate(process)
                    raise ValueError('脚本已停止：达到时间或输出上限')
                try:
                    await asyncio.wait_for(asyncio.shield(waiter),.2)
                except asyncio.TimeoutError:
                    pass
        except BaseException:
            await terminate(process)
            raise
    with logfile.open('rb') as output:
        text = output.read(32000).decode('utf-8',errors='replace')
    # Avoid echoing configured credentials if a user script inadvertently prints them.
    from .config import config
    for cfg in (config.get_llm_cfg(),config.get_embed_cfg(),config.get_image_gen_cfg(),config.get_vision_cfg()):
        secret = cfg.get('api_key')
        if secret:
            text = text.replace(secret,'[已隐藏密钥]')
    outputs=[]
    from urllib.parse import quote
    for folder, directories, files in os.walk(workspace,followlinks=False):
        for name in directories[:]:
            try:
                skills.safe_path(workspace,(Path(folder)/name).relative_to(workspace).as_posix())
            except ValueError:
                directories.remove(name)
        for name in files:
            relative=(Path(folder)/name).relative_to(workspace).as_posix()
            try:
                path=skills.safe_path(workspace,relative)
            except ValueError:
                continue
            if path.is_file() and len(outputs)<100:
                outputs.append({'name':relative,'download':f'/api/conversation-agent/tasks/{task["id"]}/outputs/{quote(relative)}'})
    task['script_files']=[v['name'] for v in outputs]
    return {'exit_code':process.returncode,'output':text,'workspace':str(workspace),'outputs':outputs,
            'note':'脚本使用当前系统用户权限；工作目录是任务输出目录，并非操作系统沙箱'}


async def execute(task, tool, args):
    return await TOOLS.dispatch(task, tool, args)


async def execute_existing(task, tool, args):
    from .api import resume, ppt
    if tool == 'list_resumes':
        # Unlike the page endpoint this must not auto-create an empty resume.
        return [{'id':p.stem,'name':str(resume._read_resume_file(p).get('name') or '未命名简历')}
                for p in sorted(resume._resumes_dir().glob('*.json'))]
    if tool in ('update_memory','delete_memory'):
        from .api import memory
        if tool == 'delete_memory':
            return await memory.delete_item('semantic','long',args['item_id'])
        return await memory.update_entry(args['item_id'],memory.EntryPatch(text=args['text'],title=args['title']))
    if tool in ('update_todo','complete_todo','delete_todo'):
        from .api import todos
        if tool == 'delete_todo':
            return await todos.delete_todo(args['item_id'])
        if tool == 'complete_todo':
            return todos.complete_todo(args['item_id'])
        from .todos import TodoPatch
        return await todos.update_todo(args['item_id'],TodoPatch.model_validate(args))
    if tool == 'read_attachment':
        from .api.attachments import find_file
        from .api.importer import _extract_text_bytes
        file = find_file(args['file_id'])
        if file is None:
            raise ValueError('当前账号中没有这个附件')
        if file.stat().st_size > 20*1024*1024:
            raise ValueError('附件超过文本解析大小，请使用 PPT 素材上传流程')
        text = await asyncio.to_thread(lambda: _extract_text_bytes(file.name, file.read_bytes()))
        if not text.strip():
            raise ValueError('该附件没有可抽取文字，请补充文字说明或到相应页面处理')
        offset=args['offset']
        return {'file_id':args['file_id'],'text':text[offset:offset+12000],
                'next_offset':offset+12000 if offset+12000<len(text) else None,
                'download':f'/api/attachments/{args["file_id"]}'}
    if tool=='query_ai_news':
        return await query_news(NewsQuery.model_validate(args))
    if tool=='search_memory':
        items=await semantic_memory.read(args['query'],top_k=12)
        for item in items:
            if len(task['sources'])>=40 and item.id not in task['sources']:
                continue
            remaining=60000-sum(len(s['text']) for key,s in task['sources'].items() if key!=item.id)
            if remaining<100:
                continue
            task['sources'][item.id]={'id':item.id,'title':str(item.metadata.get('title') or item.text[:40])[:100],
                'text':item.text[:min(6000,remaining)],'category':item.category if item.category in ('info','project','work','skill','honor') else 'other',
                'event_time':item.event_time or '',
                'topic':item.metadata.get('topic',''),'fact_key':item.metadata.get('fact_key',item.metadata.get('key','')),
                'confidence':item.metadata.get('confidence'),
                'conflict_pending':any(c.get('status')=='pending' for c in item.metadata.get('conflicts',[])),
                'attachments':[a.model_dump() for a in getattr(item,'attachments',[])]}
        return list(task['sources'].values())
    if tool=='list_todos':
        return [t.model_dump() for t in todo_store.list('all')][:100]
    if tool=='create_todo':
        if args.get('attachments'):
            raise ValueError('此工具不接受任意附件路径，请使用对话附件关联功能')
        from .api.attachments import canonicalize_attachments
        attached=canonicalize_attachments([Attachment.model_validate(a) for a in task['input']['attachments']]) if args.get('attach_current_files') else []
        payload={**args,'attachments':attached}
        item = todo_store.create(TodoInput.model_validate(payload),source='manual',
                                 source_id=f'conversation-agent:{task["id"]}:{task["calls"]}')
        return {'todo_id':item.id,'title':item.title}
    if tool=='create_todos':
        batch = TodoBatch.model_validate(args)
        if any(item.attachments for item in batch.items):
            raise ValueError('此工具不接受任意附件路径，请使用对话附件关联功能')
        from .api.attachments import canonicalize_attachments
        attached = canonicalize_attachments([Attachment.model_validate(a) for a in task['input']['attachments']]) if batch.attach_current_files else []
        items = todo_store.create_many([value.model_copy(update={'attachments':attached}) for value in batch.items],
            source='manual', source_id=f'conversation-agent:{task["id"]}:{task["calls"]}')
        return {'todo_ids':[item.id for item in items], 'items':[item.model_dump() for item in items], 'view':'todos'}
    if tool=='write_memory':
        from .api.attachments import canonicalize_attachments
        attached=canonicalize_attachments([Attachment.model_validate(a) for a in task['input']['attachments']]) if args.get('attach_current_files') else []
        item = await semantic_memory.write(MemoryItem(memory_type='semantic',storage_tier='long',
                    text=args['text'],category=args['category'],
                    attachments=attached,
                    metadata={'title':args['title'],'source':'conversation-agent'}))
        return {'memory_id':item.id}
    if tool=='prepare_resume':
        from .resume_roles import create_plan, PlanInput
        if not args.get('jd','').strip() and not args.get('research'):
            task.update(status='waiting_input',question='请补充岗位通知或职责要求；也可以回复“不补充，请联网调查岗位要求”。')
            return {'note':task['question']}
        plan = await create_plan(PlanInput.model_validate(args))
        task['draft'] = {'kind':'resume_selection','name':args['title'],'plan':plan}
        task['pending'] = {'tool':'commit_resume','arguments':{},'reason':'请核对岗位要求、拟采用和排除的素材；勾选后生成独立简历'}
        task['status'] = 'waiting_approval'
        return {'draft':task['draft'],'note':'等待用户确认；尚未保存新简历'}
    if tool=='commit_resume':
        draft = task['draft']
        if draft['kind']=='resume_selection':
            from .resume_roles import generate_plan, SelectionInput
            if 'selection' not in draft:
                raise ValueError('请先确认本次岗位素材选择')
            state = await generate_plan(draft['plan']['id'], SelectionInput.model_validate(draft['selection']))
            task['draft'] = draft = {'kind':'resume','name':draft['name'],'state':state}
        if draft['kind']!='resume':
            raise ValueError('没有简历草稿')
        rid = 'r-chat-'+task['id']
        path = resume._resume_file(rid)
        if not path.exists():
            resume._atomic_write_json(path,{'name':draft['name'],'state':draft['state']})
        return {'resume_id':rid,'view':'resume','note':'已保存独立简历，可在简历工作台继续编辑'}
    if tool=='export_resume':
        raw = resume._read_resume_file(resume._resume_file(args['resume_id']))
        if args['format']=='docx':
            response = await resume.export_docx(resume.DocxExportRequest(data=raw['state']))
        else:
            response = await resume.export_resume_pdf(resume.PdfExportRequest(data=raw['state']))
        name = f'resume.{args["format"]}'
        artifact_dir(task).mkdir(parents=True,exist_ok=True)
        (artifact_dir(task)/name).write_bytes(response.body)
        task['files'].append(name)
        return {'download':f'/api/conversation-agent/tasks/{task["id"]}/files/{name}'}
    if tool=='prepare_ppt':
        if args['query']:
            await execute(task,'search_memory',{'query':args['query']})
        upload_id=args['upload_id']
        if not upload_id and task['input']['attachments']:
            from .api.attachments import find_file
            from starlette.datastructures import UploadFile
            import io
            uploads=[]
            for item in task['input']['attachments']:
                path=find_file(item['file_id'])
                if not path or path.stat().st_size>20*1024*1024:
                    raise ValueError('PPT附件不存在或超过20MB，请到学术PPT页面上传大文件后提供素材组标识')
                uploads.append(UploadFile(io.BytesIO(path.read_bytes()),filename=item['filename']))
            if uploads:
                uploaded=await ppt.upload_files(uploads,'',False)
                upload_id=uploaded['upload_id']
        result=await ppt.make_outline(ppt.OutlineRequest(scenario=args['scenario'],page_target=args['page_target'],
                    title_hint=args['title'],user_note=task['input']['text'],upload_id=upload_id,
                    memory_ids=list(task['sources']),
                    image_selection='auto',illustration_limit=0))
        task['draft']={'kind':'ppt',**result}
        task['pending']={'tool':'generate_ppt','arguments':{},'reason':'请检查并编辑大纲，确认后生成 PPT'}
        task['status']='waiting_approval'
        return result
    if tool=='generate_ppt':
        result=await ppt.generate(ppt.GenerateRequest(outline_id=task['draft']['outline_id'],outline=task['draft']['outline']))
        child=ppt._GENERATION_TASKS.get(result['id'])
        task['ppt_id']=result['id']
        jobs.TaskStore().save(task)
        try:
            if child:
                await child
        except asyncio.CancelledError:
            if child:
                child.cancel()
            directory=ppt._pres_dir(result['id'])
            meta=ppt._read_json(directory/'meta.json')
            meta.update(status='cancelled',error='用户取消对话 Agent 的 PPT 生成')
            ppt._atomic_write_json(directory/'meta.json',meta)
            ppt.pipeline.JOBS[result['id']]={'stage':'cancelled','pct':0,'message':'用户取消',
                                           'error':'用户取消','done':True}
            raise
        status=await ppt.status(result['id'])
        if status.get('error'):
            raise ValueError('PPT 生成未完成，请在学术PPT中检查执行记录')
        return {'ppt_id':result['id'],'download':f'/api/ppt/file/{result["id"]}/deck.pptx','view':'ppt'}
    if tool=='start_job':
        child=jobs.new_task(args)
        child['status']='running'
        store=jobs.TaskStore(); store.save(child)
        jobs.ACTIVE[jobs.task_key(store,child['id'])]=asyncio.current_task()
        await jobs.run(store,child['id'])
        return {'job_task_id':child['id'],'status':store.get(child['id'])['status'],'view':'agent'}
    if tool=='start_interview':
        from . import interview_agent
        child=interview_agent.create(args,launch_now=False)
        store=jobs.TaskStore(); child['status']='running'; store.save(child)
        jobs.ACTIVE[jobs.task_key(store,child['id'])]=asyncio.current_task()
        await interview_agent.run(store,child['id'])
        return {'interview_task_id':child['id'],'status':store.get(child['id'])['status'],'view':'interview'}
    if tool=='read_skill_file':
        return {'path':args['path'],'content':skills.safe_path(snapshot_dir(task),args['path']).read_text(encoding='utf-8')[:30000]}
    if tool=='run_script':
        if skills.digest(skills.files_at(snapshot_dir(task)))!=task['skill_info']['revision']:
            raise ValueError('任务中的技能文件已变化，请重新创建任务并检查技能')
        return await run_script(task,args)
    if tool=='save_skill':
        result=skills.install(args['name'],{'SKILL.md':args['instructions'].encode(),**{k:v.encode() for k,v in args['files'].items()}})
        return {'skill':result['name'],'revision':result['revision']}
    raise ValueError('未知工具')


async def run(store, identity, approved=None):
    task=store.get(identity); safety=agent_safety.ensure(task); store.save(task)
    started=time.monotonic()
    remaining=max(.001,safety['timeout_seconds']-safety['elapsed_seconds'])
    try:
        await asyncio.wait_for(run_loop(store,identity,approved),timeout=remaining)
    except asyncio.TimeoutError:
        task=store.get(identity)
        close_tool_call(task,{'error':'运行时间上限已到，工具可能部分完成，请检查后继续','may_have_written':True})
        task['pending']=None
        agent_safety.pause(task,'timeout'); store.save(task)
    finally:
        task=store.get(identity)
        if task:
            agent_safety.ensure(task)['elapsed_seconds']+=round(time.monotonic()-started,3)
            store.save(task)


async def run_loop(store, identity, approved=None):
    task=store.get(identity)
    try:
        general_tools.workspace(task).mkdir(parents=True,exist_ok=True)
        if approved:
            task['pending']=None
            await perform(store,task,approved['tool'],approved['arguments'])
            if task['status']!='running':
                return
        while task['status']=='running':
            safety=agent_safety.ensure(task)
            if safety['steps']>=safety['max_steps']:
                agent_safety.pause(task,'steps'); store.save(task); return
            context={'request':task['input']['text'],'current_time':local_now().isoformat(timespec='minutes'),'skill':task.get('skill_info'),
                     'attachments':[{'file_id':a['file_id'],'name':a['filename'],'size':a['size']} for a in task['input']['attachments']],
                     'messages':task['messages'][-12:],
                     'observations':[{'tool':o['tool'],'result':json.loads(model_result(o['result']))} for o in task['observations'][-8:]],
                     'recent_task_results':task.get('recent_task_results',[]),
                     'permission':'approval',
                     'safety':safety,
                     'memory_sources':[{k:v for k,v in s.items() if k!='text'} for s in task.get('memory_sources',{}).values()],
                     'auto_semantic':config.settings.get('memory',{}).get('auto_semantic',True),
                     'tool_environment':{**general_tools.grants(), 'workspace':str(general_tools.workspace(task)),
                                         'discovery':'可调用工具及参数以本轮原生tools清单为准'}}
            task['calls']+=1; safety['steps']+=1; task['phase']='planning'; store.save(task)
            try:
                messages=[{'role':'system','content':CONVERSATION_AGENT_PROMPT},
                          {'role':'user','content':json.dumps(context,ensure_ascii=False)}]
                messages+=task.get('model_messages',[])
                output=await llm_client.chat(messages,temperature=.1,max_tokens=4500,tools=native_tools())
                raw=parse_json(output)
                if not isinstance(raw,dict):
                    raise ValueError('工具决策必须是 JSON 对象')
                call=raw.pop('native_call',None)
                if call:
                    task.setdefault('model_messages',[]).append({'role':'assistant','content':None,'tool_calls':[call]})
                    task['open_tool_call']=call
                decision=Decision.model_validate(raw)
                jobs.event(task,'plan',decision.reason)
                if decision.tool in ('finish','request_input'):
                    if not decision.message.strip():
                        raise ValueError('请提供回复或问题')
                    task['reply']=decision.message
                    task['status']='completed' if decision.tool=='finish' else 'waiting_input'
                    task['question']=decision.message if decision.tool=='request_input' else ''
                    close_tool_call(task,{'message':decision.message})
                    task['phase']='completed' if decision.tool=='finish' else 'waiting_input'
                    task['messages'].append({'role':'assistant','content':decision.message})
                    await remember_message(task,'assistant',decision.message)
                    jobs.event(task,decision.tool,decision.message)
                else:
                    args=validate_decision(task,decision)
                    jobs.event(task,'tool.start',f'准备调用 {decision.tool}',reason=decision.reason,arguments=args)
                    pending={'tool':decision.tool,'arguments':args,'reason':decision.reason}
                    if decision.tool in general_tools.FILE_WRITES:
                        pending['preview']=await asyncio.to_thread(general_tools.prepare_change,task,decision.tool,args)
                    if decision.tool in ('run_python','run_powershell'):
                        cwd=general_tools.safe_path(args['cwd'],task) if args['cwd'] else general_tools.workspace(task).resolve()
                        if not cwd.is_dir():
                            raise ValueError('执行目录不存在')
                        args['cwd']=str(cwd)
                    if 'item_id' in args:
                        if decision.tool in ('update_memory','delete_memory'):
                            target=next((m for m in await semantic_memory.list_all() if m.id==args['item_id']),None)
                            if target is None:
                                raise ValueError('记忆条目不存在，请重新查询')
                            pending['target']={'text':target.text,'title':target.metadata.get('title','')}
                        else:
                            target=todo_store.get(args['item_id'])
                            if target is None:
                                raise ValueError('待办不存在，请重新查询')
                            pending['target']=target.model_dump()
                    if TOOLS.needs_approval(decision.tool):
                        task['phase']='waiting_approval'
                        task.update(status='waiting_approval',pending=pending)
                    else:
                        await perform(store,task,decision.tool,args)
                task['consecutive_errors']=0
            except (ValueError,TypeError) as exc:
                task['consecutive_errors']+=1
                jobs.event(task,'validation','工具参数或模型输出无效，请修正后重试')
                # Validation errors must be observable so the planner can correct its next action.
                # Pydantic exceptions can contain user payloads; only expose a fixed message for those.
                from pydantic import ValidationError
                issue='参数不符合工具 schema，请检查必填字段、取值和类型' if isinstance(exc,ValidationError) else str(exc)[:300]
                observation(task,'validation',{'error':issue})
                close_tool_call(task,{'error':issue})
                if task['consecutive_errors']>=3:
                    raise RuntimeError('当前模型连续返回无效工具决策，请检查设置中的模型工具调用能力后继续') from None
            store.save(task)
            if task['status']!='running':
                return
    except asyncio.CancelledError:
        current=store.get(identity)
        if current and current['status']=='running':
            current.update(status='interrupted',error='运行中断，进度已保存；请检查输出后继续')
            store.save(current)
        raise
    except Exception as exc:
        detail=safe_error(exc)
        close_tool_call(task,{'error':detail})
        task.update(status='failed',error=detail)
        jobs.event(task,'error',detail)
        store.save(task)
    finally:
        jobs.ACTIVE.pop(jobs.task_key(store,identity),None)


def launch(store,task,approved=None):
    if any(key[0]==str(store.path.resolve()) for key in jobs.ACTIVE):
        raise ValueError('当前账号已有 Agent 正在运行')
    task['input']['permission']='approval'
    task.update(status='running',error='',consecutive_errors=0)
    jobs.event(task,'checkpoint','开始执行' if not task['events'] else '从检查点继续')
    store.save(task)
    runner=track_task(asyncio.create_task(run(store,task['id'],approved)), '对话 Agent')
    key=jobs.task_key(store,task['id']); jobs.ACTIVE[key]=runner
    runner.add_done_callback(lambda done:jobs.ACTIVE.pop(key,None) if jobs.ACTIVE.get(key) is done else None)


async def create(payload):
    from .api.attachments import canonicalize_attachments
    value=AgentInput.model_validate(payload)
    value.permission='approval'
    if not value.text.strip():
        raise ValueError('请输入任务')
    value.attachments=canonicalize_attachments(value.attachments)
    store=jobs.TaskStore()
    if any(key[0]==str(store.path.resolve()) for key in jobs.ACTIVE):
        raise ValueError('当前账号已有 Agent 正在运行')
    task={'id':uuid4().hex,'kind':'conversation','input':value.model_dump(),'created_at':jobs.stamp(),'updated_at':jobs.stamp(),
          'status':'created','sources':{},'events':[],'answers':[],'calls':0,'question':'','error':'',
          'materials':None,'verification':None,'resume_id':None,'todo_ids':[],'consecutive_errors':0,
          'messages':[{'role':'user','content':value.text}],'observations':[],'pending':None,'draft':None,
          'skill_info':None,'files':[],'reply':'','ppt_id':None}
    if value.skill:
        task['skill_info']=skills.snapshot(value.skill,snapshot_dir(task))
    previous=await working_memory.read(top_k=8)
    from .memory.knowledge import add_source
    for item in previous:
        if item.metadata.get('role')=='user':
            add_source(task,item.id,item.text,kind='user_message',recorded_at=item.created_at)
    recent_ids={item.metadata.get('agent_task_id') for item in previous}
    task['messages']=[{'role':item.metadata.get('role','user'),'content':item.text[:16000]}
                      for item in previous if item.metadata.get('role') in ('user','assistant')]+task['messages']
    task['recent_task_results']=[{'task_id':row['id'],'request':row['input']['text'][:300],
        'results':[{'tool':o['tool'],'result':o['result']} for o in row['observations'][-4:]
                   if len(json.dumps(o['result'],ensure_ascii=False))<=8000]} for row in store.all()
        if row.get('kind')=='conversation' and row['status']=='completed' and row['id'] in recent_ids][:3]
    await remember_message(task,'user',value.text,value.attachments)
    launch(store,task)
    return task


def prepare_restore(row):
    row['input']=AgentInput.model_validate(row['input']).model_dump()
    for key in ('messages','observations','files'):
        if not isinstance(row.get(key),list):
            raise ValueError('对话 Agent 记录无效')
    if len(row['messages'])>120 or any(not isinstance(m,dict) or m.get('role') not in ('user','assistant') or
            not isinstance(m.get('content'),str) or len(m['content'])>16000 for m in row['messages']):
        raise ValueError('对话历史无效')
    row['input']['permission']='approval'
    row.update(pending=None,draft=None,files=[],script_files=[],skill_info=None,observations=[],reply='',ppt_id=None,recent_task_results=[])
    row.update(model_messages=[],phase='interrupted')
    row.pop('open_tool_call',None)
    row.pop('safety',None);row.pop('safety_exhausted',None);row.pop('memory_sources',None)
    return row


def build_registry():
    from .interview_agent import InterviewInput
    from .memory.knowledge import RememberInput,remember
    registry = ToolRegistry()
    definitions = [
        ('search_memory','按关键词/语义检索当前账号个人记忆，获取真实经历与素材ID',Query,'read'),
        ('query_ai_news','查询AIHOT最新AI资讯、热门、日报或关键词，返回可引用的来源链接',NewsQuery,'read'),
        ('list_todos','查询当前账号真实待办、状态、日期及ID，修改前先查询',EmptyInput,'read'),
        ('create_todo','创建一项待办，可关联当前附件；日期和重复规则需有用户依据',TodoCreate,'confirm'),
        ('create_todos','原子创建一批待办，执行前允许用户核对与编辑',TodoBatch,'confirm'),
        ('write_memory','把用户明确提供的真实事实保存为长期记忆，可关联当前附件',MemoryWrite,'confirm'),
        ('update_memory','按真实记忆ID修改正文和标题，先查询原条目',MemoryEdit,'confirm'),
        ('delete_memory','按真实记忆ID删除条目及对应引用，须先查询并确认',ItemId,'confirm'),
        ('update_todo','修改真实待办，未提供字段保持原值；先list_todos查询',TodoEdit,'confirm'),
        ('complete_todo','把指定真实待办标记为完成',ItemId,'confirm'),
        ('delete_todo','删除指定真实待办，先查询并确认',ItemId,'confirm'),
        ('read_attachment','按真实file_id分段读取当前账号附件的文字，返回next_offset',AttachmentRead,'read'),
        ('list_resumes','列出当前账号已有简历ID和名称，可继续导出或定位',EmptyInput,'read'),
        ('prepare_resume','分析具体岗位JD与个人记忆素材，展示素材取舍供用户确认后生成独立简历',ResumeInput,'confirm'),
        ('export_resume','按已有resume_id导出Word或PDF，返回下载地址',ExportInput,'confirm'),
        ('prepare_ppt','根据记忆或用户附件准备PPT大纲，待用户检查编辑后生成',PptInput,'confirm'),
        ('start_job','创建求职准备任务，复用岗位匹配、材料核对及简历能力',jobs.AgentInput,'confirm'),
        ('start_interview','创建模拟面试并提出首题，后续在面试界面回答',InterviewInput,'confirm'),
        ('read_skill_file','读取用户通过/选择的Skill快照中的参考文件，不能任意读取本机文件',SkillFile,'read'),
        ('run_script','执行所选Skill快照中的Python/Node/PowerShell脚本，使用本机用户权限',ScriptInput,'execute'),
        ('save_skill','把用户要求的方法保存为新Skill，不能覆盖同名技能',SkillSave,'confirm'),
        ('finish','完成任务或直接回答用户；必须以真实观察为依据，如未成功应如实说明',ReplyInput,'read'),
        ('request_input','暂停执行并询问一个明确的缺失信息或用户选择',ReplyInput,'read'),
        ('commit_resume','确认岗位素材后生成并保存简历，仅可由内容确认流程触发',EmptyInput,'confirm'),
        ('generate_ppt','按用户确认过的大纲生成PPT，仅可由内容确认流程触发',EmptyInput,'confirm'),
    ]
    for name, description, schema, permission in definitions:
        async def handler(task, args, name=name):
            return await execute_existing(task, name, args)
        registry.register(ToolSpec(name,description,schema,permission,handler,
            discoverable=name not in ('commit_resume','generate_ppt')))
    general_tools.register(registry)
    registry.register(ToolSpec('remember_fact','判断用户明确陈述或附件中的事实值得长期记忆后主动保存；必须提供真实来源ID和逐字引文、置信度、理由；同主题自动聚合，冲突保留待确认',RememberInput,'memory',remember))
    return registry


TOOLS = build_registry()
# Compatibility names for existing integrations; permissions always derive from specs.
READ_ONLY = {s['name'] for s in TOOLS.catalog(internal=True) if s['permission']=='read'}
MUTATIONS = {s['name'] for s in TOOLS.catalog(internal=True) if s['permission']!='read'}
SCHEMAS = {s['name']:TOOLS.get(s['name']).parameters for s in TOOLS.catalog(internal=True)}
