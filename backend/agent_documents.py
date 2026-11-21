"""Low-cost built-ins: local knowledge lookup and safe new document outputs."""
import asyncio
import io
from itertools import zip_longest
import re
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from .tool_registry import ToolSpec


class KnowledgeInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    query: str = Field(min_length=1, max_length=300)
    scope: Literal['all', 'memory', 'history', 'files'] = 'all'
    limit: int = Field(default=12, ge=1, le=30)


class DocumentInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    title: str = Field(min_length=1, max_length=100)
    content: str = Field(min_length=1, max_length=100000, description='正文；支持Markdown标题、列表、表格、加粗和段落，不运行代码')
    format: Literal['docx', 'md', 'txt'] = 'docx'


async def search_knowledge(task, args):
    from .memory import episodic_memory, working_memory
    from .memory.retrieval_index import LexicalIndex, context_excerpt
    from .conversation_agent import execute_existing
    query, limit, scope = args['query'], args['limit'], args['scope']
    results = []
    if scope in ('all', 'memory', 'files'):
        memory = await execute_existing(task, 'search_memory', {'query': query, 'offset': 0, 'limit': limit})
        for item in memory['items']:
            if scope != 'files' or item.get('attachments'):
                results.append({**item, 'source_type': 'memory', 'source_label': '个人记忆',
                    'reference': f'个人记忆:{item["id"]}'})
    if scope in ('all', 'history'):
        episodes = await episodic_memory.read(query, top_k=limit)
        recent = await working_memory.list_all()
        # Working memory has no semantic search; use the same local lexical ranker.
        matches = LexicalIndex(recent).rank(query, limit=limit) if recent else []
        for item in [*episodes, *matches]:
            if item.metadata.get('agent_task_id') == task['id']:
                continue
            results.append({'id': item.id, 'text': context_excerpt(item.text, query, 2500),
                'source_type': 'history', 'source_label': '历史对话', 'created_at': item.created_at,
                'reference': f'历史对话:{item.id}', 'role': item.metadata.get('role', 'summary')})
    if scope in ('all', 'files'):
        for item in task['input'].get('attachments', []):
            results.append({'id': item['file_id'], 'title': item['filename'], 'source_type': 'attachment',
                'source_label': '本轮附件', 'reference': f'附件:{item["file_id"]}',
                'file_id': item['file_id'], 'download': f'/api/attachments/{item["file_id"]}',
                'note': '此项仅为附件目录，请用parse_document读取正文后再引用'})
    # Round robin keeps the semantic store from consuming the entire result budget.
    groups = [[r for r in results if r['source_type'] == kind] for kind in ('memory', 'history', 'attachment')]
    results = [r for group in zip_longest(*groups) for r in group if r is not None]
    seen = set()
    unique = []
    for item in results:
        key = item['reference']
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return {'items': unique[:limit], 'truncated': len(unique) > limit,
        'coverage': '相关候选，非全部知识；文件匹配基于记忆正文与附件目录，需要时分段解析原文件',
        'instruction': '按source_label区分个人记忆、历史对话和附件；模型先前回复不能当作用户真实事实'}


def document_bytes(args):
    if args['format'] != 'docx':
        return (args['title'] + '\n\n' + args['content']).encode('utf-8')
    from docx import Document
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt
    document = Document()
    style = document.styles['Normal']
    style.font.name = 'Microsoft YaHei'
    style.font.size = Pt(11)
    fonts = OxmlElement('w:rFonts')
    fonts.set(qn('w:eastAsia'), '微软雅黑')
    style.element.get_or_add_rPr().append(fonts)
    document.add_heading(args['title'], 0)
    def inline(paragraph, value, bold=False):
        for part in re.split(r'(\*\*[^*\n]+\*\*|`[^`\n]+`)', value):
            is_bold = part.startswith('**') and part.endswith('**') and len(part) > 4
            is_code = part.startswith('`') and part.endswith('`') and len(part) > 2
            run = paragraph.add_run(part[2:-2] if is_bold else part[1:-1] if is_code else part)
            if bold or is_bold:
                run.bold = True
            if is_code:
                run.font.name = 'Consolas'

    def cells(line):
        value = line.strip()
        if value.startswith('|'):
            value = value[1:]
        if value.endswith('|') and not value.endswith('\\|'):
            value = value[:-1]
        return [part.strip().replace('\\|', '|') for part in re.split(r'(?<!\\)\|', value)]

    lines = args['content'].splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if index + 1 < len(lines) and '|' in line:
            header, separator = cells(line), cells(lines[index + 1])
            if len(header) > 1 and len(separator) == len(header) and all(re.fullmatch(r':?-{3,}:?', cell) for cell in separator):
                table = document.add_table(rows=1, cols=len(header))
                table.style = 'Table Grid'
                repeat = OxmlElement('w:tblHeader')
                table.rows[0]._tr.get_or_add_trPr().append(repeat)
                for cell, value in zip(table.rows[0].cells, header):
                    inline(cell.paragraphs[0], value, bold=True)
                index += 2
                while index < len(lines) and '|' in lines[index] and lines[index].strip():
                    values = cells(lines[index])
                    if len(values) != len(header):
                        break  # Preserve malformed rows below as ordinary text.
                    for cell, value in zip(table.add_row().cells, values):
                        inline(cell.paragraphs[0], value)
                    index += 1
                continue
        heading = re.match(r'^(#{1,6})\s+(.+)', line)
        bullet = re.match(r'^\s*[-*+]\s+(.+)', line)
        numbered = re.match(r'^\s*\d+[.)、]\s+(.+)', line)
        if heading:
            inline(document.add_heading('', min(len(heading[1]), 4)), heading[2])
        elif bullet or numbered:
            inline(document.add_paragraph(style='List Bullet' if bullet else 'List Number'), (bullet or numbered)[1])
        else:
            inline(document.add_paragraph(), line)
        index += 1
    stream = io.BytesIO()
    document.save(stream)
    return stream.getvalue()


async def create_document(task, args):
    from .general_tools import workspace, collect_outputs
    # A random, exclusive new name: no paths from the model, no existing file overwrite.
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', args['title']).strip(' .')[:60] or '文档'
    name = f'document-{uuid4().hex[:8]}-{stem}.{args["format"]}'
    raw = await asyncio.to_thread(document_bytes, args)
    base = workspace(task)
    base.mkdir(parents=True, exist_ok=True)
    with (base / name).open('xb') as stream:
        stream.write(raw)
    outputs = collect_outputs(task)
    return {'name': name, 'bytes': len(raw), 'outputs': outputs,
        'note': '已使用本地内置工具生成新文件；未安装依赖、未执行模型代码、未覆盖现有文件'}


def register(registry):
    registry.register(ToolSpec('search_knowledge', '检索个人记忆、历史对话和已有附件目录；区分来源，原文件用parse_document继续读取', KnowledgeInput, 'read', search_knowledge))
    registry.register(ToolSpec('create_document', '用内置本地工具生成可下载的Word、Markdown或文本新文件，成本低；优先使用本工具，无需写脚本或安装依赖', DocumentInput, 'confirm', create_document))
