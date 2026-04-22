#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 模型客户端模块 — 类比 Go 项目中的 internal/ai/engine/

封装与大模型推理服务的所有交互逻辑:
- 视觉模型查询 (图片 + 文本 → 分析结果)
- 纯文本模型查询 (文本 → 总结报告)
- SSE 流式响应解析

类比后端概念:
- 这个模块相当于一个 HTTP Client SDK
- query_vision_model() 相当于调用下游微服务的 RPC 方法
- SSE 解析相当于 gRPC Server Streaming 的客户端消费
"""

import base64
import json
import logging
import re
from typing import Optional

import cv2
import requests

from internal.consts import (
    MODEL_NAME, VISION_MAX_TOKENS, TEXT_MAX_TOKENS,
    API_TIMEOUT_VISION, API_TIMEOUT_TEXT,
)

logger = logging.getLogger(__name__)


def _parse_sse_stream(response) -> Optional[str]:
    """
    解析 SSE (Server-Sent Events) 流式响应。

    类比: 类似 Go 中 bufio.Scanner 逐行读取 gRPC stream,
    这里逐行读取 HTTP SSE 的 'data: {...}' 格式。

    Args:
        response: requests.Response 对象 (stream=True)

    Returns:
        拼接后的完整回复文本, 过滤英文字符后的纯中文结果
    """
    full_response = ""
    for chunk in response.iter_lines():
        if not chunk:
            continue
        line = chunk.decode('utf-8')
        if line.startswith('data: [DONE]'):
            break
        if not line.startswith('data: '):
            continue
        try:
            json_data = json.loads(line[6:])  # 跳过 'data: ' 前缀
            choices = json_data.get('choices', [])
            if choices:
                delta = choices[0].get('delta', {})
                content = delta.get('content')
                if content:
                    full_response += content
        except json.JSONDecodeError:
            continue

    if not full_response:
        return None

    # 过滤英文/数字/特殊字符, 只保留中文 (适配 TTS 输出)
    return re.sub(r'[a-zA-Z0-9 .\-#*]', '', full_response.strip())


def query_vision_model(api_url: str, frame, question: str) -> Optional[str]:
    """
    查询视觉模型: 发送图片 + 文本提示, 获取分析结果。

    类比: 相当于 Go 中的 httpClient.Post() 调用下游服务,
    只不过请求体包含 base64 编码的图片。

    Args:
        api_url: 推理服务地址 (如 http://localhost:8080/v1/chat/completions)
        frame: OpenCV 帧 (numpy array)
        question: 用户提示词

    Returns:
        模型回复的中文文本, 失败返回错误信息字符串
    """
    logger.info(f"正在查询视觉模型, 问题: {question[:80]}...")

    try:
        # 将帧编码为 JPEG 字节流, 再 base64 编码
        _, buffer = cv2.imencode('.jpg', frame)
        base64_image = base64.b64encode(buffer).decode('utf-8')

        data = {
            "model": MODEL_NAME,
            "messages": [{
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                    },
                    {"type": "text", "text": question}
                ]
            }],
            "stream": True,
            "max_tokens": VISION_MAX_TOKENS,
        }

        response = requests.post(
            api_url,
            headers={'Content-Type': 'application/json'},
            json=data,
            stream=True,
            timeout=API_TIMEOUT_VISION,
        )

        if response.status_code != 200:
            msg = f"视觉模型请求失败: {response.status_code} - {response.text}"
            logger.error(msg)
            return msg

        return _parse_sse_stream(response)

    except Exception as e:
        msg = f"查询视觉模型时出错: {e}"
        logger.error(msg)
        return msg


def query_text_model(api_url: str, question: str) -> Optional[str]:
    """
    查询纯文本模型: 用于生成训练总结等不需要图片的场景。

    Args:
        api_url: 推理服务地址
        question: 提示词 (含训练历史记录)

    Returns:
        模型回复文本
    """
    logger.info(f"正在查询文本模型, 问题: {question[:100]}...")

    try:
        data = {
            "model": MODEL_NAME,
            "messages": [{
                "role": "user",
                "content": [{"type": "text", "text": question}]
            }],
            "stream": True,
            "max_tokens": TEXT_MAX_TOKENS,
        }

        response = requests.post(
            api_url,
            headers={'Content-Type': 'application/json'},
            json=data,
            stream=True,
            timeout=API_TIMEOUT_TEXT,
        )

        if response.status_code != 200:
            msg = f"文本模型请求失败: {response.status_code} - {response.text}"
            logger.error(msg)
            return msg

        return _parse_sse_stream(response)

    except Exception as e:
        msg = f"查询文本模型时出错: {e}"
        logger.error(msg)
        return msg
