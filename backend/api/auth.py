from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from .. import accounts as store
from .. import server_mode

router = APIRouter(prefix='/auth')


class Credentials(BaseModel):
    username: str
    password: str = Field(repr=False)


def set_cookie(response, token):
    response.set_cookie(store.COOKIE, token, httponly=True, samesite='strict',
                        secure=server_mode.enabled(),
                        max_age=server_mode.SESSION_SECONDS if server_mode.enabled() else 365 * 86400, path='/')


@router.get('/session')
def session(request: Request, response: Response):
    cookie = request.cookies.get(store.COOKIE)
    record = store.authenticated(cookie)
    if not cookie:
        record, token = store.remembered()
        if record:
            set_cookie(response, token)
    return {'authenticated': bool(record), 'server_mode': server_mode.enabled(),
            'account': {'id': record['id'], 'username': record['username']} if record else None}


@router.post('/register')
async def register(req: Credentials, response: Response, request: Request):
    server_mode.auth_attempt(request)
    record = store.register(req.username, req.password)
    set_cookie(response, await store.activate(record))
    return {'account': {'id': record['id'], 'username': record['username']}}


@router.post('/login')
async def login(req: Credentials, response: Response, request: Request):
    server_mode.auth_attempt(request)
    name = store.username(req.username)
    record = next((a for a in store.accounts() if a['username'] == name), None)
    if not store.verify(record, req.password):
        raise HTTPException(401, '用户名或密码不正确')
    set_cookie(response, await store.activate(record))
    return {'account': {'id': record['id'], 'username': record['username']}}


@router.post('/logout')
async def logout(request: Request, response: Response):
    if not store.authenticated(request.cookies.get(store.COOKIE)):
        raise HTTPException(401, '登录已失效')
    await store.logout(request.cookies.get(store.COOKIE))
    response.delete_cookie(store.COOKIE, path='/')
    return {'ok': True}


@router.get('/accounts')
def accounts(request: Request):
    record = store.authenticated(request.cookies.get(store.COOKIE))
    if not record:
        raise HTTPException(401, '请先登录')
    return {'accounts': [{'id': record['id'], 'username': record['username']}] if server_mode.enabled() else store.public_accounts()}
