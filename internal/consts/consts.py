#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
常量定义模块 — 类比 Go 项目中的 internal/consts/consts.go
集中管理所有常量,避免魔法字符串散落在代码各处。
"""

# ========================= 定时器 =========================
FRAME_REFRESH_INTERVAL_MS = 33       # 摄像头画面刷新间隔 (ms), 约 30fps
TIMED_ANALYSIS_INTERVAL_S = 120      # 定时自动分析间隔 (秒)
FIRST_ANALYSIS_DELAY_MS = 1000       # 首次自动分析延迟 (ms)

# ========================= 模型 =========================
MODEL_NAME = "RK3588-Qwen2-VL-2B"
VISION_MAX_TOKENS = 1000
TEXT_MAX_TOKENS = 1500
API_TIMEOUT_VISION = 30              # 视觉模型请求超时 (秒)
API_TIMEOUT_TEXT = 120               # 文本模型请求超时 (秒)

# ========================= TTS =========================
TTS_NUM_THREADS = 2
TTS_TIMEOUT = 45                     # TTS 处理超时 (秒)
AUDIO_PLAY_TIMEOUT = 60              # 音频播放超时 (秒)

# ========================= 语音识别 =========================
VOICE_OUTPUT_FILE = '/tmp/voice_recognition_output.txt'

# ========================= GUI =========================
WINDOW_TITLE = "◇ 智能健身助手"
FONT_FAMILY = "Microsoft YaHei UI"
FONT_SIZE = 10

# ========================= 信号前缀 =========================
FINAL_SUMMARY_PREFIX = "FINAL_SUMMARY:"
