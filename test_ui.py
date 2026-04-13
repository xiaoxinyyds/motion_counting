"""
UI美化功能测试脚本
测试主题切换、图标加载、布局优化等功能
"""

import sys
import os
from pathlib import Path

# 添加当前目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

def test_theme_manager():
    """测试主题管理器"""
    print("=== 测试主题管理器 ===")

    try:
        from utils.theme_manager import ThemeManager
        from PySide6.QtWidgets import QApplication

        # 创建QApplication实例（不显示窗口）
        app = QApplication([])

        # 创建主题管理器
        theme_manager = ThemeManager(app)

        # 测试可用主题
        themes = theme_manager.get_available_themes()
        print(f"可用主题: {list(themes.keys())}")

        # 测试自动主题检测
        system_dark = theme_manager.system_dark_mode
        print(f"系统深色模式检测: {system_dark}")

        # 测试主题切换
        print("测试浅色主题...")
        result = theme_manager.load_theme(theme_manager.THEME_LIGHT_TECH)
        print(f"浅色主题加载结果: {result}")

        print("测试深色主题...")
        result = theme_manager.load_theme(theme_manager.THEME_DARK_TECH)
        print(f"深色主题加载结果: {result}")

        print("测试自动主题...")
        result = theme_manager.load_theme(theme_manager.THEME_AUTO)
        print(f"自动主题加载结果: {result}")

        # 清理
        theme_manager.cleanup()
        print("主题管理器测试通过")
        return True

    except Exception as e:
        print(f"主题管理器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_icons():
    """测试图标文件"""
    print("\n=== 测试图标文件 ===")

    icon_dir = os.path.join(current_dir, "resources", "icons")

    if not os.path.exists(icon_dir):
        print(f"错误: 图标目录不存在: {icon_dir}")
        return False

    icon_files = os.listdir(icon_dir)
    print(f"找到 {len(icon_files)} 个图标文件")

    required_icons = [
        "video-file.svg", "camera.svg", "play.svg", "stop.svg",
        "reset.svg", "save.svg", "pushup.svg", "squat.svg",
        "pullup.svg", "situp.svg", "angle.svg", "count.svg", "stage.svg"
    ]

    missing_icons = []
    for icon in required_icons:
        icon_path = os.path.join(icon_dir, icon)
        if os.path.exists(icon_path):
            print(f"OK {icon}")
        else:
            print(f"FAIL {icon} (缺失)")
            missing_icons.append(icon)

    if missing_icons:
        print(f"警告: 缺失 {len(missing_icons)} 个图标")
        return False

    print("所有图标文件存在")
    return True

def test_styles():
    """测试样式表文件"""
    print("\n=== 测试样式表文件 ===")

    styles_dir = os.path.join(current_dir, "resources", "styles")

    if not os.path.exists(styles_dir):
        print(f"样式目录不存在，将在运行时自动创建: {styles_dir}")
        return True

    style_files = os.listdir(styles_dir)
    print(f"找到 {len(style_files)} 个样式表文件")

    for file in style_files:
        file_path = os.path.join(styles_dir, file)
        size = os.path.getsize(file_path)
        print(f"OK {file} ({size} 字节)")

    return True

def test_main_window_import():
    """测试主窗口导入"""
    print("\n=== 测试主窗口导入 ===")

    try:
        from main import MainWindow
        from PySide6.QtWidgets import QApplication

        app = QApplication([])

        # 测试创建主窗口实例（不显示）
        window = MainWindow()

        # 测试窗口属性
        assert hasattr(window, 'theme_manager')
        assert hasattr(window, 'video_input')
        assert hasattr(window, 'video_output')
        assert hasattr(window, 'pushButton_start')

        print("主窗口导入和初始化测试通过")

        # 测试图标设置方法
        if hasattr(window, '_setup_icons'):
            window._setup_icons()
            print("图标设置方法测试通过")

        # 测试布局优化方法
        if hasattr(window, '_optimize_layout'):
            window._optimize_layout()
            print("布局优化方法测试通过")

        return True

    except Exception as e:
        print(f"主窗口导入测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_resources():
    """测试所有资源文件"""
    print("\n=== 测试资源文件 ===")

    resources_dir = os.path.join(current_dir, "resources")

    if not os.path.exists(resources_dir):
        print(f"错误: 资源目录不存在: {resources_dir}")
        return False

    print("资源目录结构:")
    for root, dirs, files in os.walk(resources_dir):
        level = root.replace(resources_dir, '').count(os.sep)
        indent = ' ' * 2 * level
        print(f"{indent}{os.path.basename(root)}/")
        sub_indent = ' ' * 2 * (level + 1)
        for file in files:
            print(f"{sub_indent}{file}")

    return True

def run_all_tests():
    """运行所有测试"""
    print("开始UI美化功能测试")
    print("=" * 50)

    results = []

    results.append(("主题管理器", test_theme_manager()))
    results.append(("图标文件", test_icons()))
    results.append(("样式表", test_styles()))
    results.append(("资源文件", test_resources()))
    results.append(("主窗口导入", test_main_window_import()))

    print("\n" + "=" * 50)
    print("测试结果汇总:")

    all_passed = True
    for test_name, passed in results:
        status = "通过" if passed else "失败"
        print(f"{test_name}: {status}")
        if not passed:
            all_passed = False

    print("\n" + "=" * 50)
    if all_passed:
        print("所有测试通过! UI美化功能已成功集成。")
        print("\n建议下一步:")
        print("1. 运行主程序测试实际效果: python main.py")
        print("2. 测试主题自动切换功能")
        print("3. 验证所有按钮图标是否正确显示")
        print("4. 检查深色/浅色主题下的视觉效果")
    else:
        print("部分测试失败，请检查上述错误信息。")

    return all_passed

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)