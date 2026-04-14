# YOLO11运动计数系统

基于YOLO11姿态估计的智能运动计数系统，支持多种健身动作的自动计数和分析。

## 项目简介

本项目利用YOLO11-pose模型进行人体姿态估计，通过关节角度分析实现健身动作的自动计数。系统提供图形用户界面，支持视频文件和摄像头实时输入，能够准确计数俯卧撑、深蹲、引体向上、仰卧起坐等多种运动。

## 功能特性

### 🎯 核心功能
- **多种运动支持**：俯卧撑（上/左/右）、深蹲（左/右）、引体向上、仰卧起坐（左/右）
- **双输入模式**：支持视频文件分析和摄像头实时检测
- **智能计数**：基于关节角度变化自动识别动作完成次数
- **实时显示**：同时显示原始视频和YOLO检测结果
- **数据可视化**：实时显示角度、计数、运动阶段信息

### 🎨 用户界面
- **现代化GUI**：基于PySide6的现代化界面设计
- **主题切换**：支持浅色/深色主题，自动跟随系统主题
- **图标美化**：所有功能按钮均有直观图标
- **布局优化**：自适应布局，支持窗口缩放
- **详细说明**：界面包含运动方向和模型选择说明

### ⚙️ 实用功能
- **计数清零**：可随时重置计数器
- **结果保存**：可选择保存处理后的视频到`runs/`目录
- **日志记录**：详细的调试日志，便于问题排查
- **资源管理**：支持打包模式和开发模式的资源路径自动处理

## 安装说明

### 环境要求
- Python 3.11.10
- Windows 10/11（Linux/macOS需调整摄像头访问方式）

### 依赖安装
1. 安装PyTorch（支持CUDA 12.4）：
```bash
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
```

2. 安装其他依赖：
```bash
pip install -r requirements.txt
```

### 模型准备
系统需要YOLO11-pose模型文件，请确保`weights/`目录包含以下文件：
- `yolo11n-pose.pt`
- `yolo11s-pose.pt` 
- `yolo11m-pose.pt`
- `yolo11l-pose.pt`
- `yolo11x-pose.pt`

> **注意**：目前只支持`.pt`格式的PyTorch模型

## 使用说明

### 快速开始
```bash
python main.py
```

### 界面操作指南
1. **选择模型**：从下拉框选择YOLO模型（n/s/m/l/x，从小到大）
2. **选择运动**：选择要计数的运动类型和方向
3. **输入源选择**：
   - 点击"选择视频文件"按钮加载视频
   - 点击"摄像头开始"使用摄像头实时检测
4. **开始检测**：点击"视频开始"按钮开始分析
5. **控制选项**：
   - "停止"：停止当前检测
   - "计数清零"：重置计数器
   - "保存识别结果视频"：保存处理后的视频

### 运动方向说明
- **俯卧撑-上**：检测右肩、右肘、右手
- **俯卧撑-左**：检测左肩、左肘、左手
- **俯卧撑-右**：检测右肩、右肘、右手
- **深蹲-左**：检测左腰、左膝、左脚
- **深蹲-右**：检测右腰、右膝、右脚
- **引体向上**：检测右肩、右肘、右手
- **仰卧起坐-左**：检测左肩、左腰、左膝
- **仰卧起坐-右**：检测右肩、右腰、右膝

> **提示**：运动方向的选择取决于身体哪一侧距离摄像头更近。

## 模型说明

### 支持的模型
系统提供5个不同大小的YOLO11-pose模型：
- **`.pt-n`**：YOLO11n-pose - 最小，速度最快，精度较低
- **`.pt-s`**：YOLO11s-pose - 小，平衡速度与精度
- **`.pt-m`**：YOLO11m-pose - 中，推荐通用场景
- **`.pt-l`**：YOLO11l-pose - 大，精度更高
- **`.pt-x`**：YOLO11x-pose - 最大，精度最高，速度最慢

### 角度阈值配置
每个运动类型都有预设的角度阈值：
- **俯卧撑**：上角度131.0°，下角度89.0°
- **深蹲**：上角度131.0°，下角度89.0°
- **引体向上**：上角度131.0°，下角度89.0°
- **仰卧起坐**：上角度115.0°，下角度85.0°

## 开发说明

### 项目结构
```
motion-counting/
├── main.py                 # 主程序入口
├── my_yolo_interface.py    # YOLO模型接口类
├── Ui_motion_counting.py   # 自动生成的UI代码
├── qt+video+camera.py      # 早期测试版本
├── motion_counting.ui      # Qt Designer UI文件
├── requirements.txt        # 依赖包列表
├── README.md               # 项目说明
├── build.py               # 打包脚本
├── logo.ico               # 程序图标
├── image.png              # 示例图片
├── debug.log              # 日志文件示例
│
├── resources/             # 资源文件
│   ├── icons/            # 图标文件
│   │   ├── video-file.svg
│   │   ├── camera.svg
│   │   ├── play.svg
│   │   └── ...
│   └── styles/           # 样式表
│       ├── light_tech.qss
│       └── dark_tech.qss
│
├── utils/                 # 工具模块
│   └── theme_manager.py  # 主题管理器
│
├── weights/               # 模型文件
│   ├── yolo11n-pose.pt
│   ├── yolo11s-pose.pt
│   ├── ...
│   └── yolo11n-pose_ncnn_model/  # 旧版NCNN模型（已弃用）
│
├── video/                 # 示例视频
│   ├── 俯卧撑-上.mp4
│   ├── 深蹲-左.mp4
│   └── ...
│
├── runs/                  # 输出目录
│   └── yolo_output_*.avi # 处理后的视频
│
└── venv_package/         # 虚拟环境（开发用）
```

### 核心模块
1. **`yolo_workouts`类**（my_yolo_interface.py）
   - 模型加载和初始化
   - 运动类型配置管理
   - 图像和视频检测接口

2. **`MainWindow`类**（main.py）
   - 主窗口界面逻辑
   - 视频/摄像头输入处理
   - 用户交互事件处理
   - 主题和样式管理

3. **`ThemeManager`类**（utils/theme_manager.py）
   - 系统主题检测（Windows/macOS/Linux）
   - 样式表动态加载
   - 自动主题切换

### 添加新运动类型
要添加新的运动类型，需要修改以下部分：

1. 在`my_yolo_interface.py`的`motion_dic`中添加配置：
```python
"新运动名称": {
    "point_list": [关节点索引列表],  # 如[5, 7, 9]表示左肩、左肘、左手
    "up_angle": 上角度阈值,
    "down_angle": 下角度阈值
}
```

2. 在UI下拉框中添加选项（修改`motion_counting.ui`文件）

### 调试模式
系统提供详细的调试信息，可通过以下方式启用：
- 查看控制台输出的`==debug==>`日志
- 检查`logs/`目录下的日志文件
- 使用`test_ui.py`进行UI组件测试

## 打包指南

### 使用PyInstaller打包
```bash
# 基本打包
pyinstaller main.py

# 带图标和窗口模式打包
pyinstaller -w -i logo.ico main.py

# 使用自定义spec文件
pyinstaller MotionCountingSystem.spec
```

### 打包注意事项
1. **体积优化**：PyTorch和CUDA库导致打包体积较大（约1.5GB）
2. **性能考虑**：打包后首次运行可能较慢
3. **资源路径**：使用`get_resource_path()`函数处理资源文件路径
4. **依赖排除**：在spec文件中排除不必要的包减小体积

### 已知打包问题
- 打包后程序较大（1GB+）
- 运行速度可能比开发模式慢
- 建议在性能较好的机器上使用打包版本

## 常见问题

### Q: 摄像头无法打开
- **Windows**：确保摄像头权限已开启，使用`cv2.CAP_DSHOW`
- **Linux/macOS**：需要调整`cv2.VideoCapture()`参数

### Q: 模型加载失败
- 检查`weights/`目录中是否存在对应的`.pt`文件
- 确认PyTorch版本兼容性
- 检查CUDA/cuDNN配置（如需GPU加速）

### Q: 计数不准确
- 调整运动方向选择（左/右）
- 确保摄像头角度正对人体侧面
- 尝试使用更大的模型（如`.pt-m`或`.pt-l`）

### Q: 程序运行缓慢
- 使用较小的模型（`.pt-n`或`.pt-s`）
- 降低输入视频分辨率
- 关闭"保存识别结果视频"选项

## 更新日志

### v1.0.0（当前版本）
- ✅ 基于YOLO11-pose的姿态估计
- ✅ 支持8种健身动作计数
- ✅ 视频文件和摄像头双输入
- ✅ 现代化GUI界面
- ✅ 自动主题切换
- ✅ 计数结果保存功能
- ✅ 详细的调试日志

### 近期更新
- 优化UI布局和图标系统
- 添加主题自动检测功能
- 改进错误处理和用户提示

## 贡献指南

欢迎提交Issue和Pull Request改进项目！

1. Fork本仓库
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

## 致谢

- [Ultralytics YOLO11](https://github.com/ultralytics/ultralytics) - 提供优秀的YOLO模型
- [PySide6](https://www.qt.io/qt-for-python) - Qt for Python框架
- [OpenCV](https://opencv.org/) - 计算机视觉库

---

**提示**：更多技术细节请查看源代码注释和文档字符串。