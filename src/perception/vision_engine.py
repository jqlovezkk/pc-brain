"""视觉引擎模块 - 图像识别和处理

支持功能:
- 人脸检测
- 物体识别
- 颜色分析
- 图像分类

使用示例:
    >>> vision = VisionEngine(config)
    >>> result = await vision.detect_face("image.jpg")
"""

from typing import Dict, Any, Optional, List
import logging
import asyncio
import os
import cv2
import numpy as np
from datetime import datetime

logger = logging.getLogger(__name__)


class VisionEngine:
    """视觉引擎 - 图像识别和处理
    
    特性:
    - 人脸检测
    - 物体识别
    - 颜色分析
    - 实时摄像头读取
    
    Attributes:
        _config: 视觉配置
        _camera: 摄像头实例
        _face_cascade: 人脸检测器
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """初始化视觉引擎
        
        Args:
            config: 视觉配置字典
        """
        self._config = config or {}
        self._camera = None
        self._face_cascade = None
        self._initialized = False
        
        logger.info("VisionEngine初始化完成")
    
    async def initialize(self) -> bool:
        """初始化视觉引擎
        
        Returns:
            是否初始化成功
        """
        try:
            # 初始化摄像头
            camera_index = self._config.get("camera_index", 0)
            self._camera = cv2.VideoCapture(camera_index)
            
            if not self._camera.isOpened():
                logger.warning(f"无法打开摄像头 {camera_index}")
            else:
                # 设置分辨率
                width = self._config.get("width", 640)
                height = self._config.get("height", 480)
                self._camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
                self._camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
                logger.info(f"摄像头已初始化 ({width}x{height})")
            
            # 初始化人脸检测器
            cascade_path = self._config.get(
                "face_cascade",
                cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            )
            
            if os.path.exists(cascade_path):
                self._face_cascade = cv2.CascadeClassifier(cascade_path)
                logger.info("人脸检测器已加载")
            
            self._initialized = True
            return True
            
        except Exception as e:
            logger.error(f"视觉引擎初始化失败: {e}")
            return False
    
    async def capture_photo(self, save_path: str) -> bool:
        """拍照并保存
        
        Args:
            save_path: 保存路径
        
        Returns:
            是否成功
        """
        if not self._camera or not self._camera.isOpened():
            logger.error("摄像头未打开")
            return False
        
        try:
            # 连续读取几帧确保清晰
            for _ in range(5):
                ret, frame = self._camera.read()
            
            if not ret:
                logger.error("拍照失败")
                return False
            
            # 保存照片
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            cv2.imwrite(save_path, frame)
            logger.info(f"照片已保存: {save_path}")
            return True
            
        except Exception as e:
            logger.error(f"拍照失败: {e}")
            return False
    
    async def detect_faces(self, image_path: str) -> List[Dict[str, Any]]:
        """检测人脸
        
        Args:
            image_path: 图像路径
        
        Returns:
            人脸列表，每个包含位置和置信度
        """
        if not self._face_cascade:
            logger.error("人脸检测器未加载")
            return []
        
        try:
            # 读取图像
            image = cv2.imread(image_path)
            if image is None:
                logger.error(f"无法读取图像: {image_path}")
                return []
            
            # 转为灰度图
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # 检测人脸
            faces = self._face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(30, 30)
            )
            
            results = []
            for (x, y, w, h) in faces:
                results.append({
                    "x": int(x),
                    "y": int(y),
                    "width": int(w),
                    "height": int(h),
                    "center_x": int(x + w/2),
                    "center_y": int(y + h/2),
                    "timestamp": datetime.now().isoformat()
                })
            
            logger.info(f"检测到 {len(results)} 张人脸")
            return results
            
        except Exception as e:
            logger.error(f"人脸检测失败: {e}")
            return []
    
    async def analyze_colors(self, image_path: str) -> Dict[str, Any]:
        """分析图像主色调
        
        Args:
            image_path: 图像路径
        
        Returns:
            颜色分析结果
        """
        try:
            image = cv2.imread(image_path)
            if image is None:
                return {}
            
            # 转换到HSV色彩空间
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            
            # 计算平均色相
            h_mean = np.mean(hsv[:, :, 0])
            s_mean = np.mean(hsv[:, :, 1])
            v_mean = np.mean(hsv[:, :, 2])
            
            # 判断主色调
            if s_mean < 30:
                color = "灰色/白色"
            elif h_mean < 10 or h_mean > 170:
                color = "红色"
            elif h_mean < 35:
                color = "橙色/黄色"
            elif h_mean < 85:
                color = "绿色"
            elif h_mean < 125:
                color = "青色"
            elif h_mean < 160:
                color = "蓝色"
            else:
                color = "紫色/品红"
            
            result = {
                "dominant_color": color,
                "hue": float(h_mean),
                "saturation": float(s_mean),
                "value": float(v_mean),
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"颜色分析结果: {color}")
            return result
            
        except Exception as e:
            logger.error(f"颜色分析失败: {e}")
            return {}
    
    async def detect_objects_simple(self, image_path: str) -> List[Dict[str, Any]]:
        """简单物体检测（基于颜色）
        
        Args:
            image_path: 图像路径
        
        Returns:
            检测到的物体列表
        """
        try:
            image = cv2.imread(image_path)
            if image is None:
                return []
            
            # 转换到HSV
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            
            # 检测红色物体（示例）
            lower_red = np.array([0, 50, 50])
            upper_red = np.array([10, 255, 255])
            mask = cv2.inRange(hsv, lower_red, upper_red)
            
            # 查找轮廓
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            objects = []
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > 500:  # 过滤小噪点
                    x, y, w, h = cv2.boundingRect(contour)
                    objects.append({
                        "type": "red_object",
                        "x": int(x),
                        "y": int(y),
                        "width": int(w),
                        "height": int(h),
                        "area": int(area),
                        "confidence": min(area / 10000, 1.0)
                    })
            
            logger.info(f"检测到 {len(objects)} 个物体")
            return objects
            
        except Exception as e:
            logger.error(f"物体检测失败: {e}")
            return []
    
    def get_camera_frame(self) -> Optional[np.ndarray]:
        """获取当前摄像头帧
        
        Returns:
            图像数组，失败返回None
        """
        if not self._camera or not self._camera.isOpened():
            return None
        
        ret, frame = self._camera.read()
        return frame if ret else None
    
    async def release(self) -> None:
        """释放摄像头资源"""
        if self._camera and self._camera.isOpened():
            self._camera.release()
            logger.info("摄像头已释放")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取视觉引擎统计信息
        
        Returns:
            统计信息字典
        """
        return {
            "initialized": self._initialized,
            "camera_open": self._camera.isOpened() if self._camera else False,
            "face_detector_loaded": self._face_cascade is not None
        }
