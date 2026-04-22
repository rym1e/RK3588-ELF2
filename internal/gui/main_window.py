#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主窗口模块 — 类比 Go 项目中的 internal/controller/

职责: 构建GUI界面、处理用户事件、调度后台服务。
类比: 这是"Controller 层", 它:
  - 接收用户输入 (按钮点击、定时器触发)
  - 调用 Service 层 (internal/ai) 处理业务
  - 将结果渲染到 View (GUI 控件)
"""

import logging
import os
import sys
import threading
from datetime import datetime

import cv2
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap, QFont
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel,
    QVBoxLayout, QHBoxLayout, QPushButton, QTextEdit,
    QDesktopWidget, QSpacerItem, QSizePolicy,
)

from internal.ai import llm_client, tts_service
from internal.voice import voice_command
from internal.gui.styles import MAIN_STYLESHEET
from internal.consts import (
    FRAME_REFRESH_INTERVAL_MS, TIMED_ANALYSIS_INTERVAL_S,
    FIRST_ANALYSIS_DELAY_MS, FINAL_SUMMARY_PREFIX,
    WINDOW_TITLE, FONT_FAMILY, FONT_SIZE,
)

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """
    主应用窗口 — 整合 GUI 和 AI 后端逻辑。

    类比 Go 项目:
    - __init__() 相当于 main.go 中的初始化逻辑
    - trigger_*() 方法相当于 Controller 的 Handler
    - analysis_worker() 相当于异步的 Service 调用 (goroutine)
    - Signal/Slot 相当于 Go Channel 的跨线程通信
    """

    # Qt 信号: 后台线程完成分析后, 通知主线程安全更新 GUI
    # 类比: Go 中的 chan string
    analysis_complete_signal = pyqtSignal(str)

    def __init__(self, config):
        """
        Args:
            config: 配置模块 (从 manifest/config 导入)
        """
        super().__init__()
        self.cfg = config

        # ---- 状态变量 ----
        self.running = True
        self.stopped = False
        self.current_frame = None
        self.frame_lock = threading.Lock()  # 类比: sync.Mutex

        # ---- 路径 ----
        self.output_audio_file = os.path.join(self.cfg.AUDIO_OUTPUT_DIR, "audio.wav")
        os.makedirs(self.cfg.AUDIO_OUTPUT_DIR, exist_ok=True)

        # ---- Signal/Slot 连接 ----
        self.analysis_complete_signal.connect(self._handle_analysis_result)

        # ---- GUI 构建 ----
        self._init_window()
        self._init_camera()
        self._init_layout()
        self.setStyleSheet(MAIN_STYLESHEET)

        # ---- 定时器 ----
        self.analysis_timer = QTimer()
        self.analysis_timer.timeout.connect(self._trigger_timed_analysis)

        self._clear_log_files()

        # 摄像头刷新定时器 (33ms ≈ 30fps)
        self.frame_timer = QTimer()
        self.frame_timer.timeout.connect(self._update_frame)
        self.frame_timer.start(FRAME_REFRESH_INTERVAL_MS)

        # 启动后 1 秒进行首次分析
        QTimer.singleShot(FIRST_ANALYSIS_DELAY_MS, self._trigger_timed_analysis)

        logger.info("AI 健身助手 GUI 已启动")
        logger.info(f"定时分析间隔: {TIMED_ANALYSIS_INTERVAL_S} 秒")

    # ========================= 初始化方法 =========================

    def _init_window(self):
        """初始化窗口属性"""
        self.setWindowTitle(WINDOW_TITLE)
        screen = QDesktopWidget().screenGeometry()
        self.setGeometry(0, 0, screen.width(), screen.height())
        QApplication.setFont(QFont(FONT_FAMILY, FONT_SIZE))

    def _init_camera(self):
        """初始化摄像头"""
        self.camera = cv2.VideoCapture(self.cfg.CAMERA_INDEX)
        if not self.camera.isOpened():
            logger.critical(f"无法打开摄像头, 索引: {self.cfg.CAMERA_INDEX}")
            sys.exit(1)

    def _init_layout(self):
        """构建 GUI 布局 (左3:右2 分栏)"""
        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)

        main_layout = QHBoxLayout(self.main_widget)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(15)

        # ---- 左侧: 摄像头 + 按钮 ----
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(15)

        self.camera_label = QLabel()
        self.camera_label.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(self.camera_label, 1)

        btn_container = QWidget()
        btn_layout = QHBoxLayout(btn_container)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        btn_layout.setSpacing(15)
        btn_layout.addSpacerItem(QSpacerItem(40, 20, QSizePolicy.Expanding, QSizePolicy.Minimum))

        self.btn_analyze = QPushButton("◇ 语音分析")
        self.btn_analyze.setObjectName("AnalyzeButton")
        self.btn_analyze.clicked.connect(self._trigger_manual_analysis)
        btn_layout.addWidget(self.btn_analyze)

        self.btn_stop = QPushButton("◇ 停止分析")
        self.btn_stop.setObjectName("StopButton")
        self.btn_stop.clicked.connect(self._stop_services)
        btn_layout.addWidget(self.btn_stop)

        btn_layout.addSpacerItem(QSpacerItem(40, 20, QSizePolicy.Expanding, QSizePolicy.Minimum))
        left_layout.addWidget(btn_container)

        # ---- 右侧: 信息面板 ----
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(15)

        # 分析结果面板
        analysis_panel = QWidget()
        analysis_panel.setObjectName("InfoPanel")
        analysis_inner = QVBoxLayout(analysis_panel)
        title1 = QLabel("◇ 实时 AI 分析")
        title1.setObjectName("PanelTitle")
        analysis_inner.addWidget(title1)
        self.analysis_text = QTextEdit("正在启动首次自动分析...")
        self.analysis_text.setReadOnly(True)
        analysis_inner.addWidget(self.analysis_text, 1)

        # 训练总结面板
        summary_panel = QWidget()
        summary_panel.setObjectName("InfoPanel")
        summary_inner = QVBoxLayout(summary_panel)
        title2 = QLabel("◇ 训练历史及练后总结")
        title2.setObjectName("PanelTitle")
        summary_inner.addWidget(title2)
        self.summary_text = QTextEdit("训练结束后，最终生成的总结报告将显示在此处。")
        self.summary_text.setReadOnly(True)
        summary_inner.addWidget(self.summary_text, 1)

        right_layout.addWidget(analysis_panel, 1)
        right_layout.addWidget(summary_panel, 1)

        main_layout.addWidget(left, 3)
        main_layout.addWidget(right, 2)

    # ========================= 帧刷新 =========================

    def _update_frame(self):
        """每 33ms 从摄像头读取一帧并显示 (类比: Go 的 time.Ticker)"""
        if self.stopped:
            return
        ret, frame = self.camera.read()
        if not ret:
            return
        with self.frame_lock:
            self.current_frame = frame
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        q_img = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(q_img)
        self.camera_label.setPixmap(
            pixmap.scaled(self.camera_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

    # ========================= 分析触发 (Controller 层) =========================

    def _trigger_manual_analysis(self):
        """手动触发分析 — 读取语音指令并调用大模型"""
        if self.stopped:
            self.analysis_text.setPlainText("应用已停止, 无法分析。")
            return

        if self.analysis_timer.isActive():
            self.analysis_timer.stop()

        self.analysis_text.setPlainText("正在读取语音指令...")
        voice_text = voice_command.get_last_voice_command()

        if voice_text:
            logger.info(f"🎤 语音命令: '{voice_text}'")
            processed = voice_command.process_voice_command(voice_text, self.cfg.QUICK_COMMANDS)
            prompt = f"{processed}\n\n请务必用中文回答。"
        else:
            logger.warning("未检测到语音, 使用默认分析。")
            self.analysis_text.setPlainText("未检测到语音, 使用默认分析。")
            prompt = self.cfg.ANALYSIS_PROMPT

        self._start_analysis(prompt)

    def _trigger_timed_analysis(self):
        """定时触发分析 — 使用默认健身教练 Prompt"""
        if self.stopped:
            self.analysis_timer.stop()
            return
        self.analysis_text.setPlainText("正在进行定时自动分析...")
        self._start_analysis(self.cfg.ANALYSIS_PROMPT)

    def _start_analysis(self, prompt: str):
        """启动后台分析线程 (类比: go func() { ... }())"""
        with self.frame_lock:
            if self.current_frame is None:
                logger.warning("当前没有可用的摄像头帧。")
                return
            frame = self.current_frame.copy()

        self.analysis_text.setPlainText("分析中，请稍候...")
        thread = threading.Thread(
            target=self._analysis_worker,
            args=(frame, prompt),
            daemon=True,
        )
        thread.start()

    # ========================= 后台工作线程 (Service 层) =========================

    def _analysis_worker(self, frame, prompt: str):
        """
        后台线程: 调用大模型 API, 完成后通过 Signal 通知主线程。
        类比: goroutine 中调用下游服务, 然后 ch <- result
        """
        result = llm_client.query_vision_model(self.cfg.VISION_API_URL, frame, prompt)
        self.analysis_complete_signal.emit(result or "AI 分析失败。")

    def _handle_analysis_result(self, result_text: str):
        """
        主线程: 处理分析结果, 更新 GUI。
        类比: <-ch 接收结果后的回调处理。
        """
        # 训练总结的特殊处理
        if result_text.startswith(FINAL_SUMMARY_PREFIX):
            summary = result_text[len(FINAL_SUMMARY_PREFIX):]
            self.analysis_text.setPlainText("训练总结已生成完毕！")
            self.summary_text.setPlainText(summary)
            return

        # 正常分析结果
        self.analysis_text.setPlainText(result_text)
        self._save_llm_output(result_text)

        # 启动 TTS 线程 (类比: go pushService.Send())
        threading.Thread(
            target=self._tts_worker,
            args=(result_text,),
            daemon=True,
        ).start()

        # 重启定时分析
        if not self.stopped:
            self.analysis_timer.start(TIMED_ANALYSIS_INTERVAL_S * 1000)

    def _tts_worker(self, text: str):
        """后台 TTS 线程: 合成语音并播放"""
        success = tts_service.text_to_speech(
            text=text,
            tts_bin=self.cfg.TTS_BIN,
            acoustic_model=self.cfg.TTS_ACOUSTIC_MODEL,
            vocoder=self.cfg.TTS_VOCODER,
            lexicon=self.cfg.TTS_LEXICON,
            tokens=self.cfg.TTS_TOKENS,
            dict_dir=self.cfg.TTS_DICT_DIR,
            output_file=self.output_audio_file,
        )
        if success:
            tts_service.play_audio(self.output_audio_file)

    # ========================= 停止与总结 =========================

    def _stop_services(self):
        """停止训练并生成总结 (类比: graceful shutdown)"""
        logger.info("用户请求停止服务并生成总结。")
        self.running = False
        self.stopped = True

        if self.analysis_timer.isActive():
            self.analysis_timer.stop()
        if self.camera.isOpened():
            self.camera.release()

        self.camera_label.setText("训练已结束")
        self.camera_label.setStyleSheet("color: white; font-size: 24px;")
        self.analysis_text.setPlainText("正在生成最终总结...")
        self.btn_analyze.setEnabled(False)
        self.btn_stop.setEnabled(False)

        threading.Thread(target=self._summary_worker, daemon=True).start()

    def _summary_worker(self):
        """后台线程: 汇总训练记录并生成总结报告"""
        logger.info("正在生成最终总结...")
        try:
            with open(self.cfg.LLM_OUTPUT_FILE, 'r', encoding='utf-8') as f:
                history = f.read()

            if len(history.splitlines()) < 3:
                summary = "没有足够的训练数据来生成总结。"
            else:
                prompt = (
                    f"这是本次健身的全部AI分析记录, 请生成一份完整的最终总结报告。"
                    f"报告应包括: 1.整体表现总结 2.动作亮点 3.需改进的问题 "
                    f"4.具体改进建议。请使用中文。记录如下:\n\n{history}"
                )
                summary = llm_client.query_text_model(self.cfg.VISION_API_URL, prompt)

            if summary:
                self._save_final_summary(summary)
                self.analysis_complete_signal.emit(f"{FINAL_SUMMARY_PREFIX}{summary}")
            else:
                self.analysis_complete_signal.emit(f"{FINAL_SUMMARY_PREFIX}生成总结失败。")

        except FileNotFoundError:
            self.analysis_complete_signal.emit(f"{FINAL_SUMMARY_PREFIX}找不到训练记录文件。")
        except Exception as e:
            logger.error(f"生成总结出错: {e}", exc_info=True)
            self.analysis_complete_signal.emit(f"{FINAL_SUMMARY_PREFIX}生成总结时出错: {e}")

    # ========================= 文件 I/O =========================

    def _clear_log_files(self):
        """清空并初始化日志文件"""
        ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        try:
            with open(self.cfg.LLM_OUTPUT_FILE, 'w', encoding='utf-8') as f:
                f.write(f"--- AI Assistant Log Initialized at {ts} ---\n\n")
        except Exception as e:
            logger.error(f"清空日志文件失败: {e}")

        try:
            with open(self.cfg.SUMMARY_OUTPUT_FILE, 'w', encoding='utf-8') as f:
                f.write("--- Final Summary will be generated upon exit ---\n")
        except Exception as e:
            logger.error(f"清空总结文件失败: {e}")

    def _save_llm_output(self, text: str):
        """追加保存大模型输出 (类比: 写入审计日志)"""
        try:
            ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with open(self.cfg.LLM_OUTPUT_FILE, 'a', encoding='utf-8') as f:
                f.write(f"--- Response at {ts} ---\n{text}\n\n")
        except Exception as e:
            logger.error(f"保存大模型输出失败: {e}", exc_info=True)

    def _save_final_summary(self, text: str):
        """保存最终训练总结"""
        try:
            ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            with open(self.cfg.SUMMARY_OUTPUT_FILE, 'w', encoding='utf-8') as f:
                f.write("--- AI Fitness Coach Final Summary ---\n")
                f.write(f"Generated at: {ts}\n\n")
                f.write(text)
            logger.info(f"总结已保存: {self.cfg.SUMMARY_OUTPUT_FILE}")
        except Exception as e:
            logger.error(f"保存总结失败: {e}", exc_info=True)

    # ========================= 生命周期 =========================

    def closeEvent(self, event):
        """窗口关闭事件 (类比: defer cleanup())"""
        logger.info("收到关闭窗口请求, 开始清理资源...")
        self.running = False
        if self.camera.isOpened():
            self.camera.release()
        logger.info("应用已关闭。")
        event.accept()
