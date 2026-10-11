"""Model POSTs: retain working proxies, recover from proxy connection failures only."""
from __future__ import annotations

import logging
from urllib.parse import urlsplit
from urllib.request import getproxies

import httpx

log = logging.getLogger(__name__)


def has_proxy(url: str) -> bool:
    proxies = getproxies()
    return bool(proxies.get(urlsplit(url).scheme) or proxies.get('all'))


async def post_model_json(url: str, *, headers: dict, json: dict, timeout: float) -> httpx.Response:
    """Retry direct only when connection/proxy setup fails before a response.

    Do not replay read/write timeouts, broken response streams or HTTP errors:
    the provider may already have accepted a billable request in those cases.
    """
    for trust_env in (True, False):
        try:
            async with httpx.AsyncClient(timeout=timeout, trust_env=trust_env) as client:
                return await client.post(url, headers=headers, json=json)
        except (httpx.ConnectError, httpx.ProxyError):
            if not trust_env or not has_proxy(url):
                raise
            log.warning('Model proxy connection failed; trying a direct connection once')
    raise RuntimeError('模型连接未完成')
