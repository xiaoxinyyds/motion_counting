"""
主题管理器模块
负责检测系统主题、加载和管理Qt样式表(QSS)、切换应用主题
支持自动主题切换（根据系统设置）和手动主题覆盖
"""

import os
import platform
import sys
from pathlib import Path
from typing import Optional, Dict, Any

from PySide6.QtCore import QObject, Signal, QTimer, QTime
from PySide6.QtWidgets import QApplication


class ThemeManager(QObject):
    """主题管理器类"""

    # 主题切换信号
    theme_changed = Signal(str)  # 参数：主题名称

    # 主题常量
    THEME_LIGHT_TECH = "light_tech"
    THEME_DARK_TECH = "dark_tech"
    THEME_AUTO = "auto"

    def __init__(self, app: QApplication, resources_dir: str = "resources"):
        """
        初始化主题管理器

        Args:
            app: QApplication实例
            resources_dir: 资源目录路径
        """
        super().__init__()
        self.app = app
        self.resources_dir = Path(resources_dir)
        self.styles_dir = self.resources_dir / "styles"

        # 当前主题状态
        self.current_theme = self.THEME_AUTO
        self.current_theme_file = ""

        # 系统主题检测状态
        self.system_dark_mode = self._detect_system_theme()
        self.last_system_theme_check = self.system_dark_mode

        # 定时器用于定期检查系统主题变化
        self.theme_check_timer = QTimer()
        self.theme_check_timer.timeout.connect(self._check_system_theme_change)
        self.theme_check_timer.start(5000)  # 每5秒检查一次

        # 时间检测定时器（用于根据时间切换主题）
        self.time_check_timer = QTimer()
        self.time_check_timer.timeout.connect(self._check_time_based_theme)
        self.time_check_timer.start(60000)  # 每1分钟检查一次

        # 主题配置
        self.theme_config = {
            self.THEME_LIGHT_TECH: {
                "file": "light_tech.qss",
                "name": "浅色科技主题",
                "is_dark": False,
                "description": "明亮科技感主题，适合日间使用"
            },
            self.THEME_DARK_TECH: {
                "file": "dark_tech.qss",
                "name": "深色科技主题",
                "is_dark": True,
                "description": "深色科技感主题，适合夜间使用"
            }
        }

        # 确保样式目录存在
        self.styles_dir.mkdir(parents=True, exist_ok=True)

    def _detect_system_theme(self) -> bool:
        """
        检测系统是否启用深色模式

        Returns:
            bool: True表示系统使用深色模式，False表示浅色模式
        """
        system = platform.system()

        if system == "Windows":
            # Windows: 通过注册表检测
            try:
                import winreg
                key = winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
                )
                value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
                winreg.CloseKey(key)
                # Windows: 0=深色, 1=浅色
                return value == 0
            except (ImportError, FileNotFoundError, OSError):
                # 如果注册表访问失败，回退到根据时间判断
                return self._is_night_time()

        elif system == "Darwin":  # macOS
            # macOS: 通过defaults命令检测
            try:
                import subprocess
                result = subprocess.run(
                    ["defaults", "read", "-g", "AppleInterfaceStyle"],
                    capture_output=True,
                    text=True
                )
                # 如果命令成功且返回"Dark"，则是深色模式
                return result.returncode == 0 and "Dark" in result.stdout
            except (subprocess.SubprocessError, FileNotFoundError):
                return self._is_night_time()

        elif system == "Linux":
            # Linux: 尝试检测GTK或QT主题
            # 先尝试GTK
            try:
                import subprocess
                # 检查GTK主题
                result = subprocess.run(
                    ["gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"],
                    capture_output=True,
                    text=True
                )
                if result.returncode == 0:
                    theme = result.stdout.strip().lower()
                    # 如果主题名包含"dark"则是深色模式
                    return "dark" in theme
            except (subprocess.SubprocessError, FileNotFoundError):
                pass

            # 如果GTK检测失败，回退到时间判断
            return self._is_night_time()

        else:
            # 其他系统，根据时间判断
            return self._is_night_time()

    def _is_night_time(self) -> bool:
        """
        根据时间判断是否为夜间（18:00 - 6:00）

        Returns:
            bool: True表示夜间，False表示日间
        """
        current_time = QTime.currentTime()
        hour = current_time.hour()
        # 夜间: 18:00 - 6:00
        return hour >= 18 or hour < 6

    def _check_system_theme_change(self):
        """检查系统主题是否发生变化"""
        new_system_dark_mode = self._detect_system_theme()
        if new_system_dark_mode != self.last_system_theme_check:
            self.last_system_theme_check = new_system_dark_mode
            if self.current_theme == self.THEME_AUTO:
                self.apply_auto_theme()

    def _check_time_based_theme(self):
        """检查基于时间的主题切换（当使用时间检测时）"""
        if self.current_theme == self.THEME_AUTO:
            # 如果当前使用时间检测，重新应用主题
            self.apply_auto_theme()

    def apply_auto_theme(self):
        """应用自动主题（根据系统设置或时间）"""
        if self.system_dark_mode:
            self.load_theme(self.THEME_DARK_TECH)
        else:
            self.load_theme(self.THEME_LIGHT_TECH)

    def load_theme(self, theme_name: str) -> bool:
        """
        加载指定主题

        Args:
            theme_name: 主题名称

        Returns:
            bool: 是否成功加载
        """
        if theme_name == self.THEME_AUTO:
            self.current_theme = self.THEME_AUTO
            self.apply_auto_theme()
            return True

        if theme_name not in self.theme_config:
            print(f"警告: 未知主题 '{theme_name}'，使用默认主题")
            theme_name = self.THEME_LIGHT_TECH

        theme_info = self.theme_config[theme_name]
        theme_file = self.styles_dir / theme_info["file"]

        if not theme_file.exists():
            print(f"警告: 主题文件不存在: {theme_file}")
            # 尝试创建默认样式文件
            self._create_default_theme_files()
            if not theme_file.exists():
                print(f"错误: 无法创建主题文件: {theme_file}")
                return False

        try:
            with open(theme_file, 'r', encoding='utf-8') as f:
                stylesheet = f.read()

            # 应用样式表
            self.app.setStyleSheet(stylesheet)
            self.current_theme = theme_name
            self.current_theme_file = str(theme_file)

            # 发射主题切换信号
            self.theme_changed.emit(theme_name)

            print(f"主题已切换: {theme_info['name']}")
            return True

        except Exception as e:
            print(f"加载主题失败: {e}")
            return False

    def get_available_themes(self) -> Dict[str, Dict[str, Any]]:
        """获取可用主题列表"""
        return self.theme_config.copy()

    def get_current_theme(self) -> str:
        """获取当前主题名称"""
        return self.current_theme

    def get_current_theme_info(self) -> Dict[str, Any]:
        """获取当前主题信息"""
        if self.current_theme == self.THEME_AUTO:
            return {
                "name": "自动主题",
                "description": f"根据系统设置自动切换 ({'深色' if self.system_dark_mode else '浅色'}模式)",
                "is_dark": self.system_dark_mode,
                "file": "auto"
            }

        return self.theme_config.get(self.current_theme, {})

    def _create_default_theme_files(self):
        """创建默认主题文件（如果不存在）"""
        # 创建浅色科技主题
        light_tech_qss = """
/* 浅色科技主题 - 运动计数系统 */

/* 主窗口 */
QMainWindow {
    background-color: #f8f9fa;
}

/* 按钮样式 */
QPushButton {
    background-color: #2980b9;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-size: 14px;
    font-weight: bold;
    min-height: 40px;
}

QPushButton:hover {
    background-color: #3498db;
    border: 2px solid #2980b9;
}

QPushButton:pressed {
    background-color: #21618c;
}

/* 特殊按钮 */
QPushButton#pushButton_start {
    background-color: #27ae60;
}

QPushButton#pushButton_start:hover {
    background-color: #2ecc71;
}

QPushButton#pushButton_stop {
    background-color: #c0392b;
}

QPushButton#pushButton_stop:hover {
    background-color: #e74c3c;
}

QPushButton#pushButton_resetcount {
    background-color: #f39c12;
}

QPushButton#pushButton_resetcount:hover {
    background-color: #f1c40f;
}

/* 标签样式 */
QLabel {
    color: #2c3e50;
    font-family: "Microsoft YaHei UI";
}

/* 数据标签 */
QLabel#label_angel,
QLabel#label_count,
QLabel#label_stage {
    font-size: 24px;
    font-weight: bold;
    color: #2c3e50;
    padding: 10px;
    background-color: #ecf0f1;
    border-radius: 8px;
    border-left: 5px solid #3498db;
    min-height: 60px;
}

/* 视频显示区域 */
QLabel#video_input,
QLabel#video_output {
    border: 3px solid #3498db;
    border-radius: 10px;
    background-color: #2c3e50;
    color: white;
    font-size: 16px;
    padding: 5px;
}

QLabel#video_input {
    border-color: #3498db;
}

QLabel#video_output {
    border-color: #2ecc71;
}

/* 下拉框 */
QComboBox {
    border: 2px solid #bdc3c7;
    border-radius: 6px;
    padding: 8px;
    background-color: white;
    min-height: 36px;
    font-size: 14px;
}

QComboBox:hover {
    border-color: #3498db;
}

QComboBox::drop-down {
    border: none;
    width: 30px;
}

QComboBox QAbstractItemView {
    border: 2px solid #bdc3c7;
    border-radius: 6px;
    background-color: white;
    selection-background-color: #3498db;
    selection-color: white;
}

/* 文本框 */
QTextEdit {
    border: 2px solid #bdc3c7;
    border-radius: 6px;
    padding: 8px;
    background-color: white;
    font-size: 12px;
    font-family: "Microsoft YaHei UI";
}

/* 单选按钮 */
QRadioButton {
    font-size: 13px;
    color: #34495e;
}

QRadioButton::indicator {
    width: 16px;
    height: 16px;
}

QRadioButton::indicator:checked {
    background-color: #3498db;
    border: 2px solid #2980b9;
    border-radius: 8px;
}

/* 分割线 */
QFrame#line,
QFrame#line_2,
QFrame#line_3 {
    background-color: #bdc3c7;
}

/* 状态栏 */
QStatusBar {
    background-color: #ecf0f1;
    color: #7f8c8d;
    font-size: 12px;
    padding: 5px;
    border-top: 1px solid #bdc3c7;
}

/* 菜单栏 */
QMenuBar {
    background-color: #ecf0f1;
    color: #2c3e50;
    font-size: 13px;
    padding: 5px;
}

QMenuBar::item:selected {
    background-color: #3498db;
    color: white;
}
"""

        # 创建深色科技主题
        dark_tech_qss = """
/* 深色科技主题 - 运动计数系统 */

/* 主窗口 */
QMainWindow {
    background-color: #1a1a2e;
}

/* 按钮样式 */
QPushButton {
    background-color: #0f3460;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-size: 14px;
    font-weight: bold;
    min-height: 40px;
}

QPushButton:hover {
    background-color: #16213e;
    border: 2px solid #00ff00;
    box-shadow: 0 0 10px rgba(0, 255, 0, 0.3);
}

QPushButton:pressed {
    background-color: #0c2a4d;
}

/* 特殊按钮 */
QPushButton#pushButton_start {
    background-color: #00a86b;
}

QPushButton#pushButton_start:hover {
    background-color: #00ff00;
    color: #1a1a2e;
}

QPushButton#pushButton_stop {
    background-color: #c0392b;
}

QPushButton#pushButton_stop:hover {
    background-color: #ff0000;
    box-shadow: 0 0 10px rgba(255, 0, 0, 0.3);
}

QPushButton#pushButton_resetcount {
    background-color: #f39c12;
}

QPushButton#pushButton_resetcount:hover {
    background-color: #f1c40f;
    box-shadow: 0 0 10px rgba(241, 196, 15, 0.3);
}

/* 标签样式 */
QLabel {
    color: #e0e0e0;
    font-family: "Microsoft YaHei UI";
}

/* 数据标签 */
QLabel#label_angel,
QLabel#label_count,
QLabel#label_stage {
    font-size: 24px;
    font-weight: bold;
    color: #00ff00;
    padding: 10px;
    background-color: rgba(15, 52, 96, 0.8);
    border-radius: 8px;
    border-left: 5px solid #00ff00;
    border-right: 1px solid #3498db;
    border-top: 1px solid #3498db;
    border-bottom: 1px solid #3498db;
    min-height: 60px;
}

/* 视频显示区域 */
QLabel#video_input,
QLabel#video_output {
    border: 3px solid #3498db;
    border-radius: 10px;
    background-color: #0f3460;
    color: white;
    font-size: 16px;
    padding: 5px;
    box-shadow: 0 0 15px rgba(52, 152, 219, 0.5);
}

QLabel#video_input {
    border-color: #3498db;
}

QLabel#video_output {
    border-color: #00ff00;
    box-shadow: 0 0 15px rgba(0, 255, 0, 0.3);
}

/* 下拉框 */
QComboBox {
    border: 2px solid #3498db;
    border-radius: 6px;
    padding: 8px;
    background-color: #0f3460;
    color: white;
    min-height: 36px;
    font-size: 14px;
}

QComboBox:hover {
    border-color: #00ff00;
    box-shadow: 0 0 10px rgba(0, 255, 0, 0.3);
}

QComboBox::drop-down {
    border: none;
    width: 30px;
    background-color: #3498db;
    border-radius: 0 6px 6px 0;
}

QComboBox QAbstractItemView {
    border: 2px solid #3498db;
    border-radius: 6px;
    background-color: #0f3460;
    color: white;
    selection-background-color: #00ff00;
    selection-color: #0f3460;
}

/* 文本框 */
QTextEdit {
    border: 2px solid #3498db;
    border-radius: 6px;
    padding: 8px;
    background-color: #0f3460;
    color: white;
    font-size: 12px;
    font-family: "Microsoft YaHei UI";
}

/* 单选按钮 */
QRadioButton {
    font-size: 13px;
    color: #e0e0e0;
}

QRadioButton::indicator {
    width: 16px;
    height: 16px;
    border: 2px solid #3498db;
    border-radius: 8px;
    background-color: #0f3460;
}

QRadioButton::indicator:checked {
    background-color: #00ff00;
    border: 2px solid #00ff00;
}

/* 分割线 */
QFrame#line,
QFrame#line_2,
QFrame#line_3 {
    background-color: #3498db;
}

/* 状态栏 */
QStatusBar {
    background-color: #0f3460;
    color: #00ff00;
    font-size: 12px;
    padding: 5px;
    border-top: 1px solid #3498db;
    box-shadow: 0 -2px 10px rgba(0, 255, 0, 0.2);
}

/* 菜单栏 */
QMenuBar {
    background-color: #0f3460;
    color: #e0e0e0;
    font-size: 13px;
    padding: 5px;
    border-bottom: 1px solid #3498db;
}

QMenuBar::item:selected {
    background-color: #00ff00;
    color: #0f3460;
}
"""

        # 写入浅色主题文件
        light_file = self.styles_dir / "light_tech.qss"
        if not light_file.exists():
            try:
                with open(light_file, 'w', encoding='utf-8') as f:
                    f.write(light_tech_qss)
                print(f"已创建默认浅色主题文件: {light_file}")
            except Exception as e:
                print(f"创建浅色主题文件失败: {e}")

        # 写入深色主题文件
        dark_file = self.styles_dir / "dark_tech.qss"
        if not dark_file.exists():
            try:
                with open(dark_file, 'w', encoding='utf-8') as f:
                    f.write(dark_tech_qss)
                print(f"已创建默认深色主题文件: {dark_file}")
            except Exception as e:
                print(f"创建深色主题文件失败: {e}")

    def cleanup(self):
        """清理资源"""
        self.theme_check_timer.stop()
        self.time_check_timer.stop()


def create_theme_manager(app: QApplication, resources_dir: str = "resources") -> ThemeManager:
    """
    创建主题管理器实例的便捷函数

    Args:
        app: QApplication实例
        resources_dir: 资源目录路径，默认为"resources"

    Returns:
        ThemeManager实例
    """
    return ThemeManager(app, resources_dir)