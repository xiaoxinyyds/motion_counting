from PySide6.QtWidgets import QMainWindow, QFileDialog, QMessageBox, QApplication
from PySide6.QtCore import QTimer, QSize
from PySide6.QtGui import QImage, QPixmap, QIcon
from Ui_motion_counting import Ui_MainWindow
import cv2
import os
import qdarktheme
from threading import Thread
import time
from my_yolo_interface import yolo_workouts
from utils.theme_manager import create_theme_manager
import sys
import os

def get_resource_path(relative_path):
    """获取资源文件的绝对路径（支持打包和开发模式）

    支持：
    1. 单文件模式（--onefile）：使用sys._MEIPASS
    2. 文件夹模式（默认）：使用exe所在目录，优先尝试_internal子目录
    3. 开发模式：使用当前工作目录
    """
    try:
        # PyInstaller单文件模式：创建临时文件夹
        base_path = sys._MEIPASS
    except AttributeError:
        if getattr(sys, 'frozen', False):
            # 打包模式但不是单文件：使用exe所在目录
            base_path = os.path.dirname(sys.executable)
            # 尝试在_internal子目录中查找资源
            internal_path = os.path.join(base_path, '_internal')
            if os.path.exists(internal_path):
                # 如果_internal目录存在，优先使用它作为基础路径
                internal_resource_path = os.path.join(internal_path, relative_path)
                if os.path.exists(internal_resource_path):
                    return internal_resource_path
        else:
            # 开发模式：使用当前工作目录
            base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


def setup_logging():
    """设置日志记录，将输出重定向到文件以便调试"""
    import sys
    import os
    import time
    from datetime import datetime

    # 确定日志目录
    if getattr(sys, 'frozen', False):
        # 打包模式：使用exe所在目录下的logs目录
        base_dir = os.path.dirname(sys.executable)
        log_dir = os.path.join(base_dir, "logs")
    else:
        # 开发模式：使用当前目录下的logs目录
        log_dir = "logs"

    # 创建日志目录
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # 生成日志文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"motion_counting_{timestamp}.log")

    # 重定向stdout和stderr到文件
    class Logger:
        def __init__(self, original, log_file):
            self.original = original
            self.log_file = log_file

        def write(self, message):
            # 如果original为None，跳过原始写入
            if self.original is not None:
                try:
                    self.original.write(message)
                except (AttributeError, OSError):
                    # 如果原始流有问题，忽略错误
                    pass

            # 总是尝试写入日志文件
            try:
                with open(self.log_file, 'a', encoding='utf-8') as f:
                    f.write(message)
            except Exception:
                pass

        def flush(self):
            # 如果original为None，跳过刷新
            if self.original is not None:
                try:
                    self.original.flush()
                except (AttributeError, OSError):
                    pass

    # 总是创建Logger实例，即使原始流是None
    sys.stdout = Logger(sys.stdout, log_file)
    sys.stderr = Logger(sys.stderr, log_file)

    print(f"=== 运动计数系统日志开始 {datetime.now()} ===")
    print(f"日志文件: {log_file}")
    print(f"Python路径: {sys.executable}")
    print(f"工作目录: {os.getcwd()}")
    print(f"系统平台: {sys.platform}")

    return log_file


class MainWindow(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.theme_manager = None  # 主题管理器实例
        self.setupUi(self)  # 初始化UI
        self.init_sth()  # 初始化一些自己的东西
        self.init_camera()  # 初始化摄像头
        self.bind()  # 绑定事件
        self._optimize_layout()  # 优化布局和样式

    def bind(self):
        '''
        绑定事件
        '''
        self.pushButton_start.clicked.connect(self.start_video)
        self.pushButton_videofile.clicked.connect(self.open_videofile)
        self.pushButton_stop.clicked.connect(self.stop_video_camera)
        self.pushButton_camera.clicked.connect(self.startCamera)
        self.pushButton_resetcount.clicked.connect(self.set_count_offset)

    def init_camera(self):
        # 定义定时器，用于控制显示视频的帧率
        self.timer_camera = QTimer()
        # 定时到了，回调 self.show_camera
        self.timer_camera.timeout.connect(self.show_camera)
        # 要处理的视频帧图片队列，目前就放1帧图片
        self.frameToAnalyze = []
        # 启动处理视频帧独立线程
        Thread(target=self.frameAnalyzeThreadFunc, daemon=True).start()

    def init_sth(self):
        '''
        初始化一些自己的东西
        '''
        self.current_count = 0  # 计数器
        self.count_offset = 0  # 计数偏移量,可以实现次数清零
        self.statusBar().showMessage("状态：")
        self.cap = None  # 初始化cap属性为None
        self.video_path = ""   # 初始化视频路径
        self.set_filepath()
        self.file_is_playing = True  # 默认状态设置为播放
        self.video_writer = None  # 初始化视频写入对象
        # 清空视频显示区域
        self.video_input.clear()
        self.video_output.clear()

    def init_model(self):
        '''
        初始化模型
        '''
        currentModel = self.comboBox_model.currentText()
        currentMotion = self.comboBox_motion.currentText()
        print(f'==debug==>开始初始化模型')
        print(f'currentModel: {currentModel}, currentMotion: {currentMotion}')
        print(f'video_path: {self.video_path}')

        try:
            self.yolo11_model = yolo_workouts()
            print(f'==debug==>yolo_workouts实例创建成功')

            # 检查模型名称是否有效
            if currentModel not in self.yolo11_model.model_dic:
                print(f'==debug==>错误: 模型 "{currentModel}" 不在有效模型列表中')
                self.statusBar().showMessage(f"状态：模型 '{currentModel}' 无效")
                return False

            # 检查运动类型是否有效
            if currentMotion not in self.yolo11_model.motion_dic:
                print(f'==debug==>错误: 运动类型 "{currentMotion}" 不在有效运动列表中')
                self.statusBar().showMessage(f"状态：运动类型 '{currentMotion}' 无效")
                return False

            self.yolo11_model.set_model_video(currentModel, self.video_path)
            print(f'==debug==>set_model_video成功')

            self.yolo11_model.set_motion_type(currentMotion, show=False)
            print(f'==debug==>set_motion_type成功')

            print(f'==debug==>初始化模型成功')
            self.statusBar().showMessage("状态：模型初始化成功")
            return True

        except Exception as e:
            print(f'==debug==>初始化模型失败: {e}')
            import traceback
            traceback.print_exc()
            self.statusBar().showMessage(f"状态：模型初始化失败 - {str(e)}")
            return False

    def set_filepath(self):
        '''
        设置文件路径
        '''
        if self.video_path:  # 检查文件名是否为空
            self.label_filepath.setText(self.video_path)  # 显示文件路径
        else:
            self.label_filepath.setText("未选择文件")  # 显示文件路径

    def set_count_offset(self):
        '''
        设置计数偏移量，实现次数清零
        '''
        self.count_offset = self.current_count
        # 立即更新计数显示
        self.label_count.setText(f"计数: {self.current_count - self.count_offset}")
        print(f"==debug==>计数清零: current_count={self.current_count}, count_offset={self.count_offset}")

    def open_videofile(self):
        '''
        打开视频文件
        '''
        file_dialog = QFileDialog(self)
        file_dialog.setFileMode(QFileDialog.ExistingFiles)  # 设置为选择已有的文件
        file_dialog.setNameFilter("Video Files (*.mp4 *.avi *.mov *.mkv);;All Files (*)")  # 设置文件过滤器
        file_dialog.setViewMode(QFileDialog.List)  # 设置视图模式

        if file_dialog.exec():  # 如果用户选择了文件并点击了"打开"
            file_paths = file_dialog.selectedFiles()  # 获取选择的文件路径
            print(f"选择的文件路径: {file_paths}")  # 输出选择的文件路径
            if file_paths:
                self.video_path = file_paths[0]  # 只取第一个文件路径
                if self.video_path:  # 检查文件名是否为空
                    self.statusBar().showMessage(f"状态：文件 {self.video_path} 被选择")
                    print(f"选择的视频文件路径: {self.video_path}")  # 输出选择的路径
                    self.set_filepath()  # 显示文件路径
                    # 显示视频第一帧作为预览
                    self.show_video_preview()
                else:
                    self.statusBar().showMessage("状态："+"选择的文件路径为空")  # 文件名为空的提示
            else:
                self.statusBar().showMessage("状态："+"未选择文件")  # 没有选择文件的提示
        else:
            # print(f'self.video_path: {self.video_path}')
            self.statusBar().showMessage("状态："+"未选择文件")  # 取消选择文件的提示

    def show_video_preview(self):
        '''
        显示视频第一帧作为预览
        '''
        if not self.video_path:
            return

        try:
            # 打开视频文件
            video = cv2.VideoCapture(self.video_path)
            if not video.isOpened():
                print(f"==debug==>无法打开视频文件: {self.video_path}")
                return

            # 读取第一帧
            ret, frame = video.read()
            if not ret:
                print("==debug==>无法读取视频帧")
                video.release()
                return

            # 获取视频尺寸
            width = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))

            # 计算缩放比例以适应显示区域
            ratio1 = width / self.video_input.width() if self.video_input.width() > 0 else 1
            ratio2 = height / self.video_input.height() if self.video_input.height() > 0 else 1
            ratio = max(ratio1, ratio2)

            # 将BGR转换为RGB
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # 显示预览帧
            picture = QImage(frame_rgb, width, height, 3 * width, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(picture)
            pixmap.setDevicePixelRatio(ratio)
            self.video_input.setPixmap(pixmap)
            self.video_input.show()

            print(f"==debug==>视频预览显示成功: {width}x{height}")

            # 释放视频资源
            video.release()

        except Exception as e:
            print(f"==debug==>视频预览显示失败: {e}")
            import traceback
            traceback.print_exc()

    def start_video(self):
        '''
        播放视频
        '''
        self.stop_video_camera()  # 先停止播放视频和摄像头
        print("==debug==>播放视频")
        if not self.video_path:
            self.statusBar().showMessage("状态："+"请先选择视频文件")
            # 弹出对话框，提示用户选择视频文件
            QMessageBox.warning(self, "警告", "请先选择视频文件", QMessageBox.Ok)
            return
        # 初始化模型，如果失败则返回
        if not self.init_model():
            self.statusBar().showMessage("状态：模型初始化失败，请检查模型和运动类型")
            QMessageBox.warning(self, "警告", "模型初始化失败，请检查模型和运动类型选择", QMessageBox.Ok)
            return

        video = cv2.VideoCapture(self.video_path)
        if video.isOpened():
            self.statusBar().showMessage("状态："+"文件 "+self.video_path+" 打开成功")
        else:
            self.statusBar().showMessage("状态："+"文件 "+self.video_path+" 打开失败")
        # 获取输入视频的宽度
        width = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
        # 获取输入视频的高度
        height = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))
        # 获取视频帧数
        frame_number = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
        # 获取输入视频的帧率
        frame_rate = int(video.get(cv2.CAP_PROP_FPS))

        ratio1 = width / self.video_input.width()  # (label 宽度)
        ratio2 = height / self.video_input.height()  # (label 高度)
        ratio = max(ratio1, ratio2)
        # print(f'==debug==>width: {width}, height: {height},video_input.width(): {self.video_input.width()},' )
        print(f'==debug==>ratio1: {ratio1}, ratio2: {ratio2}, ratio: {ratio}')
        self.file_is_playing = True  # 默认状态设置为播放

        # 视频输出路径
        out_path = "./runs/" + "yolo_output_" + \
            os.path.splitext(os.path.basename(self.video_path))[0] + ".avi"
        # 创建一个视频写入对象，用于将处理后的视频保存为.avi文件
        if self.radioButton_saveoutput.isChecked():
            self.video_writer = cv2.VideoWriter(out_path, cv2.VideoWriter_fourcc(
                *"mp4v"), frame_rate, (width, height))
            print("==debug==>创建视频写入对象")
        else:
            self.video_writer = None
        while video.isOpened() and self.file_is_playing:
            self.statusBar().showMessage("状态："+"文件 "+self.video_path+" 播放中")
            ret, frame = video.read()
            if not ret:
                break
            # 将BGR格式的帧转换为RGB格式
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # 显示原始视频
            # 将图片转换为 Qt 格式 QImage:QImage(bytes,width,height,format)
            picture = QImage(frame_rgb, width, height, 3 * width, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(picture)
            # 按照缩放比例自适应 label 显示
            pixmap.setDevicePixelRatio(ratio)
            self.video_input.setPixmap(pixmap)
            self.video_input.show()

            # 显示处理后的视频# yolo11前向计算
            self.show_yolo_frame(frame=frame_rgb, width=width, height=height,
                                 ratio=ratio)
            cv2.waitKey(5)
            # delay = 1000 / 60, cv2.waitKey(int(delay))  # 60 FPS

        video.release()  # 释放资源
        if self.video_writer is not None:
            self.video_writer.release()  # 释放视频写入对象
            print("==debug==>视频写入结束")
        if self.file_is_playing:
            self.statusBar().showMessage("状态："+"文件 "+self.video_path+" 播放完毕")
        else:
            self.video_input.clear()  # 清空视频显示区域
            self.video_output.clear()  # 清空视频显示区域
            self.statusBar().showMessage("状态："+"文件 "+self.video_path+" 播放停止")

    def startCamera(self):
        # 参考 https://docs.opencv.org/3.4/dd/d43/tutorial_py_video_display.html
        # 在 windows上指定使用 cv2.CAP_DSHOW 会让打开摄像头快很多，
        # 在 Linux/Mac上 指定 V4L, FFMPEG 或者 GSTREAMER
        self.stop_video_camera()  # 先停止播放视频和摄像头
        # 初始化模型，如果失败则返回
        if not self.init_model():
            self.statusBar().showMessage("状态：模型初始化失败，请检查模型和运动类型")
            QMessageBox.warning(self, "警告", "模型初始化失败，请检查模型和运动类型选择", QMessageBox.Ok)
            return

        # 创建一个视频写入对象，用于将处理后的视频保存为.avi文件
        print("==debug==>播放摄像头")
        # if self.cap is None:
        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            print("1号摄像头不能打开")
            return ()

        if self.timer_camera.isActive() == False:  # 若定时器未启动
            self.timer_camera.start(50)

    def show_camera(self):
        '''
        播放摄像头
        '''

        ret, frame = self.cap.read()  # 从视频流中读取
        if not ret:
            return
        # height, width, channels = frame.shape
        # print(f"帧的高度: {height}, 帧的宽度: {width}")
        # ratio1 = width / self.video_input.width()  # (label 宽度)
        # ratio2 = height / self.video_input.width()  # (label 高度)
        # ratio = max(ratio1, ratio2)
        # 把读到的16:10帧的大小重新设置
        frame = cv2.resize(frame, (640, 480))
        # 视频色彩转换回RGB，OpenCV images as BGR
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        qImage = QImage(frame.data, frame.shape[1], frame.shape[0],
                        QImage.Format_RGB888)  # 变成QImage形式

        pixmap = QPixmap.fromImage(qImage)
        # 按照缩放比例自适应 label 显示
        # pixmap.setDevicePixelRatio(ratio)
        self.video_input.setPixmap(pixmap)
        self.video_input.show()
        # 往显示视频的Label里 显示QImage
        # self.video_input.setPixmap(QPixmap.fromImage(qImage))
        # 如果当前没有处理任务
        if not self.frameToAnalyze:
            self.frameToAnalyze.append(frame)
        pass

    def stop_video(self):
        '''
        停止视频
        '''
        print("==debug==>停止视频")
        self.file_is_playing = False
        self.video_input.clear()  # 清空视频显示区域
        self.video_output.clear()  # 清空视频显示区域

    def stop_camera(self):
        print("==debug==>停止摄像头")
        self.timer_camera.stop()  # 关闭定时器
        if self.cap is not None:
            self.cap.release()  # 释放视频流
        self.video_input.clear()  # 清空视频显示区域
        self.video_output.clear()  # 清空视频显示区域

    def frameAnalyzeThreadFunc(self):
        while True:
            # print("==debug==>frameAnalyzeThreadFunc")
            if not self.frameToAnalyze:
                time.sleep(0.01)
                continue
            frame = self.frameToAnalyze.pop(0)
            # 把读到的帧的大小重新设置
            frame = cv2.resize(frame, (640, 480))
            self.show_yolo_frame(
                frame=frame, width=640, height=480, ratio=1)
            # time.sleep(0.5)

    def show_yolo_frame(self, frame, width, height, ratio):
        # print(f'debug==>show_yolo_frame: {frame.shape} frame.dtype: {frame.dtype}')
        # 显示 yolo11 的输出结果
        yolo_output, angle_data, count_data, stage_data = self.yolo11_model.detect_image(
            frame)
        print(
            f'==debug==>angle_data: {angle_data}, count_data: {count_data}, stage_data: {stage_data}')

        # 即使没有计数数据，也显示检测结果
        if count_data is None or len(count_data) == 0:
            print("==debug==>count_data is None or empty - 显示检测结果但不更新计数")
            # 仍然更新UI显示，使用默认值
            self.label_angel.setText("角度: --")
            self.label_count.setText(f"计数: {self.current_count - self.count_offset}")
            self.label_stage.setText("阶段: --")
        else:
            self.current_count = count_data[0]
            # 安全地更新角度显示
            if angle_data is not None and len(angle_data) > 0:
                self.label_angel.setText(f"角度: {angle_data[0]:.2f}")
            else:
                self.label_angel.setText("角度: --")

            # 更新计数显示
            self.label_count.setText(f"计数: {count_data[0]-self.count_offset}")

            # 安全地更新阶段显示
            if stage_data is not None and len(stage_data) > 0:
                self.label_stage.setText(
                    "阶段: 上" if stage_data[0] == 'up' else "阶段: 下" if stage_data[0] == 'down' else f"阶段: {stage_data[0]}")
            else:
                self.label_stage.setText("阶段: --")

        # 总是显示检测结果图像（即使没有计数）
        # print(f'==debug==>yolo_output: {yolo_output.shape} yolo_output.dtype: {yolo_output.dtype}')
        if yolo_output is not None:
            if self.radioButton_saveoutput.isChecked():  # 保存视频
                self.video_writer.write(cv2.cvtColor(yolo_output, cv2.COLOR_RGB2BGR))  # 将处理后的帧写入输出视频
            outpicture = QImage(yolo_output, width, height, 3 * width, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(outpicture)
            # 按照缩放比例自适应 label 显示
            pixmap.setDevicePixelRatio(ratio)
            self.video_output.setPixmap(pixmap)
            self.video_output.show()
        else:
            print("==debug==>yolo_output is None - 没有检测结果图像")

    def stop_video_camera(self):
        self.stop_video()
        self.stop_camera()
        self.count_offset = 0
        self.current_count = 0

    def _optimize_layout(self):
        """
        优化界面布局和样式
        """
        # 设置主窗口属性
        self.setWindowTitle("运动计数系统 - YOLO11姿态估计")

        # 设置整体边距和间距
        self.centralwidget.layout().setContentsMargins(15, 15, 15, 15)
        self.centralwidget.layout().setSpacing(15)

        # 设置视频显示区域的属性
        self.video_input.setStyleSheet("""
            QLabel {
                border: 2px solid #3498db;
                border-radius: 8px;
                background-color: #2c3e50;
                color: white;
                font-size: 14px;
                padding: 5px;
            }
        """)
        self.video_output.setStyleSheet("""
            QLabel {
                border: 2px solid #2ecc71;
                border-radius: 8px;
                background-color: #2c3e50;
                color: white;
                font-size: 14px;
                padding: 5px;
            }
        """)

        # 设置数据标签的提示文本
        self.label_angel.setToolTip("当前检测到的关节角度")
        self.label_count.setToolTip("当前运动计数")
        self.label_stage.setToolTip("当前运动阶段：上/下")

        # 设置按钮提示文本
        self.pushButton_videofile.setToolTip("选择视频文件进行运动计数")
        self.pushButton_camera.setToolTip("启动摄像头进行实时运动计数")
        self.pushButton_start.setToolTip("开始播放选中的视频")
        self.pushButton_stop.setToolTip("停止视频播放或摄像头")
        self.pushButton_resetcount.setToolTip("将计数器重置为零")
        self.radioButton_saveoutput.setToolTip("保存处理后的视频到runs目录")

        # 设置下拉框提示文本
        self.comboBox_model.setToolTip("选择YOLO模型类型和大小")
        self.comboBox_motion.setToolTip("选择要计数的运动类型")

        # 设置文本框只读
        self.textEdit_explain.setReadOnly(True)

        # 添加状态栏初始消息
        self.statusBar().showMessage("就绪 - 选择运动项目并开始计数")

        # 设置窗口图标
        if hasattr(self, 'theme_manager') and self.theme_manager:
            # 如果主题管理器可用，可以添加主题相关设置
            pass

        # 设置按钮图标
        self._setup_icons()

    def _setup_icons(self):
        """
        设置UI控件的图标
        """
        import os

        # 图标目录路径
        icon_dir = get_resource_path(os.path.join("resources", "icons"))

        # 检查图标目录是否存在
        if not os.path.exists(icon_dir):
            print(f"警告: 图标目录不存在: {icon_dir}")
            return

        # 按钮图标设置
        icon_size = QSize(24, 24)

        # 视频文件按钮
        video_file_icon = os.path.join(icon_dir, "video-file.svg")
        if os.path.exists(video_file_icon):
            self.pushButton_videofile.setIcon(QIcon(video_file_icon))
            self.pushButton_videofile.setIconSize(icon_size)

        # 摄像头按钮
        camera_icon = os.path.join(icon_dir, "camera.svg")
        if os.path.exists(camera_icon):
            self.pushButton_camera.setIcon(QIcon(camera_icon))
            self.pushButton_camera.setIconSize(icon_size)

        # 开始按钮
        play_icon = os.path.join(icon_dir, "play.svg")
        if os.path.exists(play_icon):
            self.pushButton_start.setIcon(QIcon(play_icon))
            self.pushButton_start.setIconSize(icon_size)

        # 停止按钮
        stop_icon = os.path.join(icon_dir, "stop.svg")
        if os.path.exists(stop_icon):
            self.pushButton_stop.setIcon(QIcon(stop_icon))
            self.pushButton_stop.setIconSize(icon_size)

        # 计数清零按钮
        reset_icon = os.path.join(icon_dir, "reset.svg")
        if os.path.exists(reset_icon):
            self.pushButton_resetcount.setIcon(QIcon(reset_icon))
            self.pushButton_resetcount.setIconSize(icon_size)

        # 保存视频单选按钮（使用保存图标）
        save_icon = os.path.join(icon_dir, "save.svg")
        if os.path.exists(save_icon):
            # 注意：QRadioButton也可以设置图标
            self.radioButton_saveoutput.setIcon(QIcon(save_icon))
            self.radioButton_saveoutput.setIconSize(QSize(16, 16))

        # 数据标签图标（可选，可以设置在文本前）
        # 这里我们可以在标签文本前添加图标，但需要修改文本
        # 暂时不添加，保持简洁

        # 设置窗口图标
        window_icon = get_resource_path("logo.ico")
        if os.path.exists(window_icon):
            self.setWindowIcon(QIcon(window_icon))

        print("图标设置完成")


def main():
    # 设置日志记录（仅在打包模式下或需要调试时）
    if getattr(sys, 'frozen', False):
        log_file = setup_logging()
        print(f"=== 打包模式，日志已启用 ===")
    else:
        print(f"=== 开发模式，控制台输出 ===")

    app = QApplication()

    # 创建主题管理器并应用自动主题
    theme_manager = create_theme_manager(app, get_resource_path("resources"))
    theme_manager.load_theme("auto")  # 自动根据系统设置切换主题

    # 保留qdarktheme作为备选（可选）
    # qdarktheme.setup_theme("light")  # 原美化页面

    window = MainWindow()
    window.show()

    # 将主题管理器传递给主窗口以便后续使用
    window.theme_manager = theme_manager

    app.exec()


if __name__ == '__main__':
    main()
