#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
语音识别服务模块 — 类比 Go 项目中的 internal/ai/cmd/ (独立子服务)

封装语音识别(ASR)相关逻辑:
- 管理 SenseVoice ASR 子进程
- 解析 ASR 输出并写入文件
- 读取最新语音指令
- 快捷命令匹配

类比后端概念:
- voice_service 是一个独立的"消费者进程" (类似 MQ Consumer)
- 它持续监听麦克风输入, 将结果写入"消息队列"(文件)
- get_last_voice_command() 相当于从队列中 Pop 最新消息
- process_voice_command() 相当于消息路由/命令模式的 Dispatch
"""

import logging
import os
from typing import Optional

from internal.consts import VOICE_OUTPUT_FILE

logger = logging.getLogger(__name__)


def get_last_voice_command() -> Optional[str]:
    """
    从语音识别输出文件中读取最新的语音指令。

    类比: 相当于 redis.LPop() 获取队列中最新消息。
    文件的每一行是一条识别结果, 我们取最后一条非空行。

    Returns:
        最新的语音指令文本, 如果没有则返回 None
    """
    try:
        if not os.path.exists(VOICE_OUTPUT_FILE):
            logger.warning(f"语音输入文件不存在: {VOICE_OUTPUT_FILE}")
            return None

        with open(VOICE_OUTPUT_FILE, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        # 从文件尾部倒序查找第一条非空行
        for line in reversed(lines):
            stripped = line.strip()
            if stripped:
                return stripped

        logger.warning(f"语音输入文件为空: {VOICE_OUTPUT_FILE}")
        return None
    except Exception as e:
        logger.error(f"读取语音文件时出错: {e}")
        return None


def process_voice_command(voice_text: str, quick_commands: dict) -> str:
    """
    处理语音指令: 匹配快捷命令或直接透传。

    类比: 相当于消息路由器 (Message Router / Command Pattern),
    根据关键词匹配预定义的处理逻辑。

    Args:
        voice_text: 用户的语音文本
        quick_commands: 快捷命令映射表 {"关键词": "对应prompt"}

    Returns:
        处理后的 prompt 文本
    """
    for command, prompt in quick_commands.items():
        if command in voice_text:
            logger.info(f"🔄 匹配到快捷命令: {command}")
            return prompt
    return voice_text
