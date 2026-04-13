"""
打包脚本 - 将运动计数系统打包为Windows可执行文件
使用PyInstaller打包，包含所有依赖和资源文件
"""

import PyInstaller.__main__
import os
import shutil
import sys
import time


def clean_build_dirs():
    """清理之前的构建目录"""
    dirs_to_remove = ['build', 'dist', '__pycache__']
    for dir_name in dirs_to_remove:
        if os.path.exists(dir_name):
            try:
                shutil.rmtree(dir_name)
                print(f"[OK] 已删除目录: {dir_name}")
            except Exception as e:
                print(f"[ERROR] 删除目录 {dir_name} 失败: {e}")


def check_resources():
    """检查必要的资源文件是否存在"""
    required_dirs = ['resources', 'weights']
    required_files = ['logo.ico', 'motion_counting.ui']

    print("检查资源文件...")

    # 检查目录
    for dir_name in required_dirs:
        if not os.path.exists(dir_name):
            print(f"[ERROR] 错误: 缺少目录 '{dir_name}'")
            return False
        else:
            print(f"[OK] 目录 '{dir_name}' 存在")

    # 检查文件
    for file_name in required_files:
        if not os.path.exists(file_name):
            print(f"[ERROR] 错误: 缺少文件 '{file_name}'")
            return False
        else:
            print(f"[OK] 文件 '{file_name}' 存在")

    # 检查weights目录中是否有模型文件
    model_files = list(os.listdir('weights'))
    if not model_files:
        print("[ERROR] 警告: weights目录为空，没有模型文件")
    else:
        print(f"[OK] weights目录包含 {len(model_files)} 个文件")

    return True


def build_exe():
    """使用PyInstaller构建exe"""
    print("\n开始打包运动计数系统...")
    print("=" * 60)

    start_time = time.time()

    try:
        PyInstaller.__main__.run([
            'main.py',
            '--name=MotionCountingSystem',
            '--windowed',          # 无控制台窗口
            '--icon=logo.ico',

            # 添加资源文件
            '--add-data=resources;resources',
            '--add-data=weights;weights',
            '--add-data=motion_counting.ui;.',

            # 处理PySide6插件
            '--hidden-import=PySide6.QtXml',
            '--hidden-import=PySide6.QtSvg',
            '--hidden-import=PySide6.QtCore',
            '--hidden-import=PySide6.QtGui',
            '--hidden-import=PySide6.QtWidgets',

            # 处理Ultralytics/YOLO
            '--hidden-import=ultralytics',
            '--hidden-import=ultralytics.yolo',
            '--hidden-import=ultralytics.yolo.v8',
            '--collect-all=ultralytics',

            # 处理PyTorch
            '--hidden-import=torch',
            '--hidden-import=torchvision',
            '--hidden-import=torchaudio',

            # 排除测试文件减少体积（注意：不能排除unittest，PyTorch需要它）
            '--exclude-module=matplotlib.tests',
            '--exclude-module=numpy.random._examples',
            '--exclude-module=torch.test',

            # 其他选项
            '--clean',
            '--noconfirm',         # 不询问确认
        ])

        end_time = time.time()
        build_time = end_time - start_time

        print("=" * 60)
        print(f"[OK] 打包完成！耗时: {build_time:.1f}秒")
        print(f"输出文件夹: dist/MotionCountingSystem/")

        # 检查输出目录
        output_dir = "dist/MotionCountingSystem"
        if os.path.exists(output_dir):
            exe_path = os.path.join(output_dir, "MotionCountingSystem.exe")
            if os.path.exists(exe_path):
                exe_size = os.path.getsize(exe_path) / (1024 * 1024)  # MB
                print(f"可执行文件大小: {exe_size:.1f} MB")
            print(f"输出目录内容: {len(os.listdir(output_dir))} 个文件/文件夹")

        return True

    except Exception as e:
        print("=" * 60)
        print(f"[ERROR] 打包失败: {e}")
        return False


def create_readme():
    """创建README文件到输出目录"""
    readme_content = """运动计数系统 - 使用说明

一、系统要求
1. Windows 10/11 64位操作系统
2. 无需安装Python或CUDA
3. 建议至少4GB内存
4. 需要摄像头（用于实时计数）或视频文件

二、功能说明
1. 运动计数：支持俯卧撑、深蹲、引体向上、仰卧起坐等运动
2. 视频分析：可导入MP4、AVI等视频文件进行离线分析
3. 实时计数：通过摄像头进行实时运动计数
4. 结果保存：可保存处理后的视频到runs目录

三、使用方法
1. 运行 MotionCountingSystem.exe
2. 选择运动类型（下拉框）
3. 选择模型类型（推荐使用 .pt-n 或 .pt-s）
4. 点击"选择视频文件"或"摄像头"开始计数
5. 使用"重置计数"按钮清零计数器

四、常见问题
1. 如果程序无法启动，请安装VC++运行库
2. 摄像头无法打开：检查摄像头权限或尝试其他摄像头编号
3. 模型加载慢：首次加载需要时间，请耐心等待
4. 输出视频保存在 runs/ 目录中

五、文件结构
MotionCountingSystem/
├── MotionCountingSystem.exe      # 主程序
├── resources/                    # 资源文件（图标、样式）
├── weights/                      # 模型文件
├── runs/                         # 输出目录（运行时创建）
└── motion_counting.ui           # 界面文件

六、技术支持
如有问题，请检查日志文件或联系开发者。

祝您使用愉快！
"""

    output_dir = "dist/MotionCountingSystem"
    if os.path.exists(output_dir):
        readme_path = os.path.join(output_dir, "README.txt")
        try:
            with open(readme_path, 'w', encoding='utf-8') as f:
                f.write(readme_content)
            print(f"[OK] 已创建README文件: {readme_path}")
        except Exception as e:
            print(f"[ERROR] 创建README文件失败: {e}")


def main():
    """主函数"""
    print("运动计数系统 - EXE打包工具")
    print("=" * 60)

    # 检查资源文件
    if not check_resources():
        print("\n[ERROR] 资源文件检查失败，请确保所有必要文件存在")
        return

    # 清理构建目录
    clean_build_dirs()

    # 构建exe
    if build_exe():
        # 创建README文件
        create_readme()

        print("\n" + "=" * 60)
        print("打包完成！下一步：")
        print("1. 测试 dist/MotionCountingSystem/MotionCountingSystem.exe")
        print("2. 检查所有功能是否正常")
        print("3. 将整个 dist/MotionCountingSystem/ 文件夹分发给用户")
    else:
        print("\n[ERROR] 打包失败，请检查错误信息")


if __name__ == '__main__':
    main()