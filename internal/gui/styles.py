#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI 样式表模块 — 类比 Go 项目中的前端样式/模板层

集中管理 PyQt5 的 QSS 样式, 与业务逻辑分离。

类比后端概念:
- QSS 相当于 Web 项目中的 CSS
- 集中管理而非散落在各个 Widget 构造函数中
"""

# 主题色常量
DARK_BG = "#1e2a40"
PANEL_BG = "rgba(38, 50, 70, 0.7)"
ACCENT_CYAN = "#00ffff"
ACCENT_BLUE = "#00aaff"
ACCENT_RED = "#ff4757"
TEXT_COLOR = "#d0d0d0"
TEXT_WHITE = "#ffffff"


MAIN_STYLESHEET = f"""
QMainWindow, #main_widget {{
    background-color: {DARK_BG};
}}

QLabel {{
    color: {TEXT_COLOR};
    font-size: 14px;
}}

QWidget#InfoPanel {{
    background-color: {PANEL_BG};
    border-radius: 12px;
    border: 1px solid rgba(0, 255, 255, 0.2);
}}

QLabel#PanelTitle {{
    color: {TEXT_WHITE};
    font-size: 15px;
    font-weight: bold;
    padding: 5px 12px;
    border-bottom: 1px solid rgba(0, 255, 255, 0.2);
}}

#analysis_container, #summary_container {{
    padding: 8px;
}}

QTextEdit {{
    background-color: transparent;
    border: none;
    color: {TEXT_COLOR};
    font-size: 13px;
    padding: 0px 8px;
}}

#camera_label {{
    background-color: #000000;
    border: 2px solid {ACCENT_CYAN};
    border-radius: 12px;
}}

QPushButton {{
    color: white;
    font-size: 14px;
    font-weight: bold;
    border-radius: 12px;
    padding: 8px 18px;
    border: 1px solid transparent;
    min-height: 36px;
}}

QPushButton#AnalyzeButton {{
    background-color: {ACCENT_BLUE};
}}

QPushButton#AnalyzeButton:hover {{
    background-color: #00cfff;
    border: 1px solid {TEXT_WHITE};
}}

QPushButton#StopButton {{
    background-color: {ACCENT_RED};
}}

QPushButton#StopButton:hover {{
    background-color: #ff6b81;
    border: 1px solid {TEXT_WHITE};
}}

QPushButton:disabled {{
    background-color: #505050;
    color: #a0a0a0;
}}
"""
