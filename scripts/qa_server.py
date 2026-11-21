"""Synthetic-only visual test host; never imported by the production application."""
import argparse,asyncio,json,os,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,required=True);args=parser.parse_args()
directory=Path(os.environ['PM_DATA_DIR']).resolve()
assert directory.is_relative_to((ROOT/'build').resolve()),'QA must use build/ isolated data'
from backend.main import app
from backend import accounts
from backend.runtime_paths import account_scope
from backend.daily_reminders import daily_reminders
from backend import daily_reminders as reminder_module
from backend.memory.schema import MemoryItem
from fastapi.responses import JSONResponse, HTMLResponse

QA_TIME_MS=1795161600000
# The browser already uses this synthetic time. Keep the isolated reminder host
# on the same date so a real midnight cannot resurrect a modal mid-screenshot.
# This module is never imported by production; reminder confirmation is unchanged.
reminder_module.local_now=lambda:datetime.fromtimestamp(QA_TIME_MS/1000,timezone(timedelta(hours=8)))
account=accounts.register('视觉验收账号','synthetic-qa-password')
asyncio.run(accounts.activate(account))
with account_scope(account['id']):
    snap=daily_reminders.snapshot();daily_reminders.acknowledge(snap['date'],snap['review_id'])
state='empty'
TEXT='合成研究项目：雷达数据处理、数据核验与实验复现。'
items=[MemoryItem(id=f'{i+1:032x}',memory_type='semantic',storage_tier='long',text=TEXT*8,metadata={'title':TEXT*3},category='project',created_at=1795000000000,updated_at=1795000000000).model_dump() for i in range(8)]
task={'id':'f'*32,'kind':'conversation','input':{'text':TEXT,'permission':'automatic'},'status':'completed','created_at':'2026-11-20T00:00:00','updated_at':'2026-11-20T00:00:00','reply':'## 资料核对完成\n\n'+TEXT*16,'error':'','events':[],'observations':[],'calls':2,'pending':None,'outputs':[],'question':''}
paths={'/api/stats','/api/memory/entries','/api/skills','/api/ppt/list','/api/conversation-agent/tasks'}

@app.post('/qa/state')
async def set_state(request:__import__('fastapi').Request):
    global state
    value=(await request.json())['state']
    assert value in {'empty','long','loading','error','recoverable'}
    state=value
    if value == 'recoverable':
        import hashlib
        from backend.pptgen import pipeline
        from backend.pptgen.spec import DeckSpec, DeckSlide, Outline, OutlineSlide
        with account_scope(account['id']):
            pid='synthetic-resume'
            pdir=pipeline.presentation_dir(pid)
            outline=Outline(scenario='literature', title='合成恢复验证', illustration_limit=0, slides=[OutlineSlide(title='资料核验')])
            spec=DeckSpec(scenario='literature', qa_profile='group-meeting', title='合成恢复验证', slides=[DeckSlide(title='资料核验', bullets=['仅供隔离检查'])])
            pipeline._atomic_write_json(pdir/'generation-input.json', {'schema':1,'outline':outline.model_dump(),'source_texts':[['test','合成资料'*100]],'memories_text':'（无）'})
            pipeline._atomic_write_json(pdir/'generation-checkpoint.json', {'schema':1,'input_sha256':hashlib.sha256((pdir/'generation-input.json').read_bytes()).hexdigest(),'spec':spec.model_dump(),'warnings':[]})
            pipeline._atomic_write_json(pdir/'meta.json', {'id':pid,'title':'合成恢复验证','status':'failed','created_at':'2026-11-20','error':'合成中断','failed_stage':'write'})
            def render(spec, directory):
                pipeline._atomic_write_json(directory/'deck.json', spec.model_dump())
                (directory/'deck.pptx').write_bytes(b'synthetic-qa-artifact')
            pipeline._run_node_renderer=render
            pipeline.detect_tools=lambda: {}
            pipeline._render_previews=lambda *args: None
            pipeline._run_qa=lambda *args: ({'issues':[]},[])
    return {'state':state}

@app.middleware('http')
async def fixtures(request,call_next):
    path=request.url.path
    if path=='/':
        html=(ROOT/'frontend/index.html').read_text(encoding='utf-8')
        freeze='<script>const NativeDate=Date;globalThis.Date=class extends NativeDate{constructor(...a){super(...(a.length?a:[1795161600000]))}static now(){return 1795161600000}};</script>'.replace('1795161600000',str(QA_TIME_MS))
        # Disable entrance transforms before the first render/scrollIntoView, rather than mid-animation.
        stable='<style>*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}</style>'
        return HTMLResponse(html.replace('<head>','<head>'+freeze+stable))
    if path == '/api/ppt/list' and state == 'recoverable': return await call_next(request)
    if path in paths and request.method=='GET':
        mode=state
        if mode=='loading':await asyncio.sleep(60)
        if mode=='error':return JSONResponse({'detail':'合成加载失败，请重试'},503)
        populated=mode=='long'
        if path=='/api/stats':
            return JSONResponse({'totals':{'semantic':128 if populated else 0,'episodic':8 if populated else 0,'attachments':6 if populated else 0},'todos':{'completed':3,'total':8} if populated else {},'growth':[{'date':'2026-11-18','count':20},{'date':'2026-11-19','count':80},{'date':'2026-11-20','count':128}] if populated else [],'by_category':{'project':80,'work':48} if populated else {},'top_accessed':[{'title':TEXT*4,'count':25}] if populated else []})
        if path=='/api/memory/entries':return JSONResponse(items if populated else [])
        if path=='/api/skills':return JSONResponse({'directory':'C:/SyntheticQA/skills','skills':[{'name':'research-helper','description':TEXT*5,'enabled':True}] if populated else []})
        if path=='/api/ppt/list':return JSONResponse({'items':[{'id':'synthetic-ppt','title':TEXT*4,'scenario_label':'研究进展 / 组会汇报','page_count':12,'created_at':'2026-11-20','status':'done'}] if populated else []})
        if path=='/api/conversation-agent/tasks':return JSONResponse({'tasks':[task] if populated else []})
    if path=='/api/conversation-agent/tasks/'+'f'*32:return JSONResponse(task)
    return await call_next(request)

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=args.port,log_level='warning',access_log=False)
