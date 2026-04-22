#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TTS (Text-to-Speech) 服务模块 — 类比 Go 项目中的 internal/ai/tools/

封装文字转语音和音频播放逻辑:
- 调用 sherpa-onnx-offline-tts 将文本合成为 WAV 音频
- 调用 aplay 通过蓝牙音箱播放

类比后端概念:
- 这个模块相当于一个封装好的"消息推送 SDK"
- text_to_speech() 相当于 pushService.Send()
- subprocess.run() 相当于 exec.Command()
"""

import logging
import os
import subprocess

from internal.consts import TTS_NUM_THREADS, TTS_TIMEOUT, AUDIO_PLAY_TIMEOUT

logger = logging.getLogger(__name__)


def text_to_speech(
    text: str,
    tts_bin: str,
    acoustic_model: str,
    vocoder: str,
    lexicon: str,
    tokens: str,
    dict_dir: str,
    output_file: str,
) -> bool:
    """
    将文本合成为语音文件 (WAV)。

    Args:
        text: 要合成的文本
        tts_bin: TTS 可执行文件路径
        acoustic_model: 声学模型路径
        vocoder: 声码器路径
        lexicon: 发音词典路径
        tokens: 音素表路径
        dict_dir: 分词词典目录
        output_file: 输出音频文件路径

    Returns:
        合成是否成功
    """
    logger.info("开始进行文字转语音...")
    try:
        cmd = [
            tts_bin,
            f"--matcha-acoustic-model={acoustic_model}",
            f"--matcha-vocoder={vocoder}",
            f"--matcha-lexicon={lexicon}",
            f"--matcha-tokens={tokens}",
            f"--matcha-dict-dir={dict_dir}",
            f"--num-threads={TTS_NUM_THREADS}",
            f"--output-filename={output_file}",
            text,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=TTS_TIMEOUT)

        if result.returncode == 0 and os.path.exists(output_file):
            logger.info(f"TTS 成功, 音频已保存: {output_file}")
            return True
        else:
            logger.error(f"TTS 失败: {result.stderr}")
            return False
    except Exception as e:
        logger.error(f"TTS 处理失败: {e}")
        return False


def play_audio(audio_file: str) -> bool:
    """
    播放音频文件 (通过 aplay → PulseAudio → 蓝牙音箱)。

    Args:
        audio_file: WAV 音频文件路径

    Returns:
        播放是否成功
    """
    logger.info(f"正在播放音频: {audio_file}")
    try:
        subprocess.run(
            ['aplay', audio_file],
            check=True,
            capture_output=True,
            text=True,
            timeout=AUDIO_PLAY_TIMEOUT,
        )
        logger.info(f"音频播放完毕: {audio_file}")
        return True
    except Exception as e:
        logger.error(f"播放音频时发生错误: {e}")
        return False
