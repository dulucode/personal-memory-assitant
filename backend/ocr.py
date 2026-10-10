"""视觉模型 OCR：用视觉语言模型（VL）识别证书/文档图片。

使用硅基流动的 OpenAI 兼容接口（与 embedding 同平台同 key），
模型可通过 settings.vision.model 配置，默认 Qwen2.5-VL-32B-Instruct。
输出：结构化的记忆条目字段（title/category/text/event_time/tags）。
"""
from __future__ import annotations

import base64
import json
import logging
import re

import httpx

from .config import config

log = logging.getLogger(__name__)

DEFAULT_VL_MODEL = "Qwen/Qwen2.5-VL-32B-Instruct"

OCR_PROMPT = """你是证书/文档识别助手。请识别这张图片的内容，提取为个人记忆条目字段。
仅返回 JSON 对象：
  {"title": "简短标题",
   "category": "honor|info|project|work|skill|preference|other",
   "text": "识别出的完整内容描述（机构/级别/时间等，看不清的不要编造）",
   "event_time": "图片中出现的日期，如 2024-06；没有则空串",
   "tags": ["标签1", "标签2"]}
判定：获奖证书/奖状=honor；成绩单/毕业证/学位证=info；技能等级证=skill；其他=other。
图片模糊或不是证书/文档类内容时，也要给出你能判断的最佳结果。
仅返回 JSON，不要其它内容。"""


def _vision_cfg() -> dict:
    """视觉模型配置：默认复用 embedding 的平台与 key。"""
    emb = config.get_embed_cfg()
    vision = config.settings.get("vision", {}) or {}
    return {
        "base_url": vision.get("base_url") or emb.get("base_url", ""),
        "api_key": vision.get("api_key") or emb.get("api_key", ""),
        "model": vision.get("model") or DEFAULT_VL_MODEL,
    }


def is_image(filename: str) -> bool:
    return filename.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"))


async def ocr_image(data: bytes) -> dict | None:
    """调用视觉模型识别图片，返回字段 dict；失败返回 None（调用方回退文件名启发式）。"""
    cfg = _vision_cfg()
    if not cfg["base_url"] or not cfg["api_key"]:
        log.info("视觉模型未配置，跳过 OCR")
        return None

    data_url = "data:image/png;base64," + base64.b64encode(data).decode("ascii")
    body = {
        "model": cfg["model"],
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": data_url}},
                {"type": "text", "text": OCR_PROMPT},
            ],
        }],
        "temperature": 0.1,
        "max_tokens": 500,
    }
    try:
        async with httpx.AsyncClient(timeout=90) as client:
            r = await client.post(
                cfg["base_url"].rstrip("/") + "/chat/completions",
                headers={"authorization": f"Bearer {cfg['api_key']}"},
                json=body,
            )
            r.raise_for_status()
            raw = r.json()["choices"][0]["message"]["content"] or ""
        m = re.search(r"\{.*\}", raw, re.S)
        if not m:
            return None
        obj = json.loads(m.group(0))
        return {
            "title": str(obj.get("title", "")).strip(),
            "category": str(obj.get("category", "other")).strip(),
            "text": str(obj.get("text", "")).strip(),
            "event_time": str(obj.get("event_time", "")).strip(),
            "tags": [str(t) for t in (obj.get("tags") or [])][:6],
        }
    except Exception as e:
        log.warning("OCR 识别失败: %s", e)
        return None
