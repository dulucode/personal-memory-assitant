"""Require a fresh document and actual application readiness after navigation."""
import json
from uuid import uuid4


def navigate(run, host):
    # A unique URL prevents a previously rendered page from satisfying readiness
    # if navigation times out before the new document is committed.
    url=host.rstrip('/')+'/?qa_navigation='+uuid4().hex
    recovered=False
    try:
        run('open',url)
    except RuntimeError as exc:
        message=str(exc).lower()
        if 'timed out' not in message and 'os error 10060' not in message:raise
        recovered=True
    condition='''location.href===%s && document.readyState!=='loading' &&
        !!window.pmAccount && !document.body.classList.contains('account-locked') &&
        [...document.querySelectorAll('link[rel="stylesheet"]')].every(e=>!!e.sheet)''' % json.dumps(url)
    # Never retry actions, swallow UI assertions or accept a stale document.
    # Streaming/optional background requests need not finish for the app to work.
    run('wait','--fn',condition)
    return {'navigation_timeout_recovered':recovered,'fresh_document_and_styles_required':True}
