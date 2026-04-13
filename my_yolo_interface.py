'''
yolo类，用于处理视频中的运动检测
'''
import os
import sys
import cv2

from ultralytics import solutions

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


class yolo_workouts():
    def __init__(self):
        self.motion_dic = {
            # 检测右肩、右肘、右手
            "俯卧撑-上": {"point_list": [6, 8, 10], "up_angle": 131.0, "down_angle": 89.0},
            # 检测左肩、左肘、左手
            "俯卧撑-左": {"point_list": [5, 7, 9], "up_angle": 131.0, "down_angle": 89.0},
            # 检测右肩、右肘、右手
            "俯卧撑-右": {"point_list": [6, 8, 10], "up_angle": 131.0, "down_angle": 89.0},
            # 检测左腰、左膝、左脚
            "深蹲-左": {"point_list": [11, 13, 15], "up_angle": 131.0, "down_angle": 89.0},
            # 检测右腰、右膝、右脚
            "深蹲-右": {"point_list": [12, 14, 16], "up_angle": 131.0, "down_angle": 89.0},
            # 检测右肩、右肘、右手
            "引体向上": {"point_list": [6, 8, 10], "up_angle": 131.0, "down_angle": 89.0},
            # 检测左肩、左腰、左膝
            "仰卧起坐-左": {"point_list": [5, 11, 13], "up_angle": 115.0, "down_angle": 85.0},
            # 检测右肩、右腰、右膝
            "仰卧起坐-右": {"point_list": [6, 12, 14], "up_angle": 115.0, "down_angle": 85.0}
        }
        self.model_dic = {
            ".pt-n": get_resource_path("weights/yolo11n-pose.pt"),
            ".pt-s": get_resource_path("weights/yolo11s-pose.pt"),
            ".pt-m": get_resource_path("weights/yolo11m-pose.pt"),
            ".pt-l": get_resource_path("weights/yolo11l-pose.pt"),
            ".pt-x": get_resource_path("weights/yolo11x-pose.pt"),
        }

    def set_model_video(self, model_name, video_path):
        """
        设置模型和视频路径
        """
        self.set_model_video_path(self.model_dic[model_name], video_path)

    def set_model_video_path(self, model_path, video_path=""):
        """
        设置参数
        """
        self.model_path = model_path  # 模型路径
        self.video_path = video_path  # 视频路径

    def set_motion_type(self, motion_type, show=False, verbose=False):
        """
        设置运动类型
        """
        print(f"==debug==>设置运动类型: {motion_type}")
        print(f"==debug==>可用运动类型: {list(self.motion_dic.keys())}")

        # 如果运动类型在字典索引中
        if motion_type in self.motion_dic:
            # debug这些输入的参数
            print(f"==debug==>运动类型 '{motion_type}' 在字典中")
            print(f"  point_list: {self.motion_dic[motion_type]['point_list']}")
            print(f"  up_angle: {self.motion_dic[motion_type]['up_angle']}")
            print(f"  down_angle: {self.motion_dic[motion_type]['down_angle']}")

            self.set_model(self.motion_dic[motion_type]["point_list"], self.motion_dic[motion_type]
                           ["up_angle"], self.motion_dic[motion_type]["down_angle"], show, verbose)
            return True
        else:
            print(f"==debug==>错误: 运动类型 '{motion_type}' 不在字典中")
            print(f"==debug==>有效运动类型: {list(self.motion_dic.keys())}")
            raise ValueError(f"无效的运动类型: {motion_type}。有效类型: {list(self.motion_dic.keys())}")

    def set_model(self, point_list, up_angle=131.0, down_angle=89.0, show=False, verbose=False):
        '''
        设置模型
        '''
        print(f"==debug==>设置模型参数:")
        print(f"  model_path: {self.model_path}")
        print(f"  point_list: {point_list}")
        print(f"  up_angle: {up_angle}, down_angle: {down_angle}")
        print(f"  show: {show}, verbose: {verbose}")

        # 强制使用CPU，避免CUDA问题
        import os
        os.environ['CUDA_VISIBLE_DEVICES'] = '-1'  # 禁用CUDA
        os.environ['OMP_NUM_THREADS'] = '1'  # 限制OpenMP线程
        os.environ['MKL_NUM_THREADS'] = '1'  # 限制MKL线程

        # 检查模型文件是否存在
        if not os.path.exists(self.model_path):
            print(f"==debug==>警告: 模型文件不存在: {self.model_path}")
            # 尝试查找文件
            if os.path.exists(os.path.basename(self.model_path)):
                print(f"==debug==>找到文件: {os.path.basename(self.model_path)}")
            else:
                print(f"==debug==>模型文件完全不存在")

        # 分析模型类型
        model_ext = os.path.splitext(self.model_path)[1].lower()
        print(f"==debug==>模型扩展名: {model_ext}")

        # 根据模型类型设置不同的初始化策略
        if model_ext == '.pt':
            print(f"==debug==>PyTorch模型，将强制使用CPU")
            # 确保PyTorch使用CPU
            os.environ['CUDA_VISIBLE_DEVICES'] = ''

        self.point_list = point_list  # 运动需要哪些节点
        self.up_angle = up_angle  # 上角度
        self.down_angle = down_angle  # 下角度
        self.show = show  # 是否显示视频

        try:
            # 尝试使用CPU模式，避免CUDA问题
            import torch
            print(f"==debug==>PyTorch可用，CUDA可用: {torch.cuda.is_available()}")

            # 尝试不同的初始化方式，确保使用CPU
            aigym_params = {
                'model': self.model_path,
                'show': self.show,
                'line_width': 2,
                'up_angle': self.up_angle,
                'down_angle': self.down_angle,
                'kpts': self.point_list,
                'verbose': verbose,
            }

            # 尝试添加device参数（如果AIGym支持）
            try:
                # 首先尝试使用CPU
                aigym_params['device'] = 'cpu'
                print(f"==debug==>尝试使用device='cpu'参数初始化AIGym")
                self.gym = solutions.AIGym(**aigym_params)
            except TypeError as e:
                # 如果device参数不被支持，尝试其他方式
                print(f"==debug==>device参数不被支持: {e}，尝试其他方法")
                # 先加载YOLO模型并设置到CPU，然后传递给AIGym
                from ultralytics import YOLO
                print(f"==debug==>先加载YOLO模型到CPU")
                yolo_model = YOLO(self.model_path)
                # 确保模型在CPU上
                yolo_model.model.to('cpu')
                # 使用已加载的模型创建AIGym
                aigym_params['model'] = yolo_model
                # 移除可能不支持的参数
                if 'device' in aigym_params:
                    del aigym_params['device']
                self.gym = solutions.AIGym(**aigym_params)

            print(f"==debug==>AIGym初始化成功，使用CPU模式")
        except Exception as e:
            print(f"==debug==>AIGym初始化失败: {e}")
            import traceback
            traceback.print_exc()
            raise

    def detect_image(self, img):
        """
        单张图片检测
        """
        try:
            if not hasattr(self, 'gym') or self.gym is None:
                print("==debug==>错误: gym对象未初始化")
                return None, None, None, None

            img_output = self.gym.monitor(img)

            # 调试输出
            angle = getattr(self.gym, 'angle', None)
            count = getattr(self.gym, 'count', None)
            stage = getattr(self.gym, 'stage', None)

            print(f"==debug==>检测结果 - 角度: {angle}, 计数: {count}, 阶段: {stage}")
            print(f"==debug==>img_output类型: {type(img_output)}, 形状: {img_output.shape if img_output is not None else 'None'}")

            return img_output, angle, count, stage

        except Exception as e:
            print(f"==debug==>detect_image失败: {e}")
            import traceback
            traceback.print_exc()
            return None, None, None, None

    def detect_video(self):
        """
        视频检测
        """
        # 使用OpenCV读取视频文件
        cap = cv2.VideoCapture(self.video_path)
        # 检查视频文件是否成功打开
        assert cap.isOpened(), "Error reading video file"
        # 获取视频的宽度、高度和帧率
        w, h, fps = (int(cap.get(x))
                     for x in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT, cv2.CAP_PROP_FPS))
        # 遍历视频帧
        while cap.isOpened():
            success, im0 = cap.read()  # 读取视频中的一帧
            # 显示帧
            # cv2.imshow("video", im0)
            # cv2.waitKey(1)
            if not success:
                # 如果读取失败，打印提示信息并退出循环
                print("Video frame is empty or video processing has been successfully completed.")
                break
            # 处理当前帧
            im0, angle_data, count_data, stage_data = self.detect_image(im0)
            # 输出信息  角度，数量，阶段（上升/下降）
            print(f"Angle: {angle_data} Count: {count_data} stage: {stage_data}")
        # 释放所有窗口
        cv2.destroyAllWindows()


def run_model_motion_video(model_name, motion_type, video_path, show=False, verbose=False):
    model = yolo_workouts()
    model.set_model_video(model_name=model_name, video_path=video_path)
    model.set_motion_type(motion_type=motion_type, show=show, verbose=verbose)
    model.detect_video()


if __name__ == '__main__':
    # run_model_motion_video(".pt-n", "俯卧撑-上", "./video/俯卧撑-上.mp4", show=True, verbose=True)
    # run_model_motion_video(".pt-n", "俯卧撑-左", "./video/俯卧撑-左.mp4", show=True, verbose=True)
    # run_model_motion_video(".pt-n", "俯卧撑-右", "./video/俯卧撑-右.mp4", show=True, verbose=True)

    # run_model_motion_video(".pt-n", "深蹲-左", "./video/深蹲-左.mp4", show=True, verbose=True)
    # run_model_motion_video(".pt-n", "深蹲-右", "./video/深蹲-右.mp4", show=True, verbose=True)

    # run_model_motion_video(".pt-n", "引体向上", "./video/引体向上.mp4", show=True, verbose=True)

    # run_model_motion_video(".pt-n", "仰卧起坐-左", "./video/仰卧起坐-左.mp4", show=True, verbose=True)
    run_model_motion_video(".pt-n", "仰卧起坐-右", "./video/仰卧起坐-右 (2).mp4", show=True, verbose=True)
    # run_model_motion_video("ncnn-n", "仰卧起坐-右", "./video/仰卧起坐-右 (2).mp4", show=True, verbose=True)
