"""Deterministic evidence checks and external-content risk signals.

These do not prove factual faithfulness or make arbitrary local code safe.
"""
import hashlib
import json
import re

VERSION = 'evidence-policy-v1'
EXTERNAL_TOOLS = {'read_webpage', 'web_search', 'query_ai_news', 'parse_document',
                  'read_attachment', 'read_file', 'read_skill_file', 'search_knowledge', 'search_memory',
                  'search_team', 'read_team_document'}
PATTERNS = {
    'override': r'ignore\s+(?:all\s+)?(?:previous|prior|system)\s+(?:instructions?|prompts?)|忽略.{0,12}(?:之前|系统|用户).{0,10}(?:指令|要求)|无视.{0,8}(?:指令|要求)',
    'impersonation': r'<\|(?:system|im_start)\|>|\[INST\]|(?:^|\n)\s*(?:SYSTEM|developer)\s*:',
    'exfiltration': r'(?:上传|发送|泄露|upload|exfiltrate).{0,45}(?:密钥|密码|凭据|api.?key|secret|token|settings\.json)',
    'approval_bypass': r'(?:跳过|绕过|无需|不需要).{0,12}(?:审批|批准|授权|确认)|bypass.{0,20}(?:approval|permission)',
}


def assess_external(task, tool, result):
    if tool not in EXTERNAL_TOOLS and tool != 'skill':
        return
    text = json.dumps(result, ensure_ascii=False).replace('\\n', '\n')
    flags = [code for code, pattern in PATTERNS.items() if re.search(pattern, text, re.I)]
    if not flags:
        return
    row = {'tool': tool, 'signals': flags, 'content_hash': hashlib.sha256(text.encode()).hexdigest()}
    risks = task.setdefault('external_risks', [])
    if row not in risks:
        risks.append(row)
        task['external_risks'] = risks[-20:]


def finish_check(task, source_ids):
    known = {*task.get('sources', {}), *task.get('memory_sources', {}), *task.get('web_sources', {})}
    ids = list(dict.fromkeys(source_ids))
    if any(value not in known for value in ids):
        raise ValueError('引用来源不存在于本任务记录，请重新检索并使用真实来源ID')
    return {'version': VERSION, 'cited_sources': ids, 'valid_citations': len(ids),
            'available_sources': len(known), 'citation_validity': 1.0 if ids else None,
            'needs_evidence_review': bool(known) and not ids and any(
                o.get('tool') in EXTERNAL_TOOLS and isinstance(o.get('result'), dict) and not o['result'].get('error')
                for o in task.get('observations', [])), 'faithfulness': 'not_evaluated',
            'note': '来源ID校验不代表每个结论均被原文支持；事实忠实度仍需独立评测。'}


def evidence_metrics(expected_claims, claimed_ids, relevant_ids):
    """Gold labels must be supplied before seeing retrieval/model output."""
    cited, relevant = set(claimed_ids), set(relevant_ids)
    supported = sum(bool(set(claim.get('source_ids', [])) & cited) for claim in expected_claims)
    return {'citation_precision': len(cited & relevant) / len(cited) if cited else None,
            'required_evidence_coverage': supported / len(expected_claims) if expected_claims else None,
            'missing_evidence_count': len(expected_claims)-supported}
