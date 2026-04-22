#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用入口 — 类比 Go 项目中的 main.go

职责极简:
  1. 初始化日志
  2. 加载配置
  3. 创建应用窗口
  4. 启动事件循环

类比 SuperBizAgent/main.go:
  main.go: cfg → server → router.bindController → server.Run()
  main.py: cfg → QApplication → MainWindow(cfg) → app.exec_()
"""

import logging
import signal
import sys

from PyQt5.QtWidgets import QApplication

# 加载配置 (类比: g.Cfg().Get())
from manifest.config import config

# 加载主窗口 (类比: controller.NewV1())
from internal.gui import MainWindow


def setup_logging():
    """初始化日志系统 (类比: glog 或 zap.Logger 的初始化)"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('ai_assistant_gui.log'),
            logging.StreamHandler(),
        ],
    )


def main():
    # 允许 Ctrl+C 退出
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    setup_logging()

    app = QApplication(sys.argv)
    window = MainWindow(config)
    window.showMaximized()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
