from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field
from ..memory import semantic_memory
from ..memory import knowledge
from ..config import config

router=APIRouter(prefix='/memory')


@router.get('/graph')
async def graph(focus:str='',category:str='',q:str='',limit:int=150):
    items=await semantic_memory.list_all()
    if category and category!='all': items=[it for it in items if it.category==category]
    if q: items=[it for it in items if q.casefold() in (it.text+' '+str(it.metadata.get('title',''))+' '+' '.join(it.tags)).casefold()]
    try: return knowledge.graph(items,focus,limit=max(10,min(250,limit)))
    except ValueError as exc: raise HTTPException(404,str(exc)) from None


class Preview(BaseModel):
    item_ids:list[str]=Field(default_factory=list,max_length=120)
    offset:int=Field(default=0,ge=0)


class Apply(BaseModel):
    group_ids:list[str]=Field(default_factory=list,max_length=40)


@router.post('/organize/preview')
async def preview(payload:Preview):
    cfg=config.get_llm_cfg()
    if not cfg.get('api_key') or not cfg.get('base_url'): raise HTTPException(400,'请先配置文字模型，再分析整理建议')
    try: return await knowledge.propose(payload.item_ids,payload.offset)
    except ValueError as exc: raise HTTPException(422,str(exc)) from None
    except Exception: raise HTTPException(502,'模型未能完成整理分析，记忆未修改，请稍后重试') from None


@router.post('/organize/{identity}/apply')
async def apply(identity:str,payload:Apply):
    try: return await knowledge.apply_plan(identity,payload.group_ids)
    except ValueError as exc: raise HTTPException(409,str(exc)) from None
