"""
鼠标坐标工具
功能：
1. 实时显示鼠标当前坐标
2. 通过F11键记录坐标点(可记录两个点)
3. 通过F12键截图(当x1和x2都存在时)
4. 提供三种操作模式：记录坐标1、记录坐标2和清空记录
"""

import tkinter as tk
import pyautogui
import threading
import queue
import time
from dataclasses import dataclass
from pynput import keyboard

@dataclass
class MouseEvent:
    """鼠标事件数据类"""
    type: str  # 事件类型：'move'(移动)或'record'(记录)
    x: int = 0  # x坐标
    y: int = 0  # y坐标

class GlobalMouseListener(threading.Thread):
    """全局鼠标监听器线程"""
    def __init__(self, event_queue):
        """
        初始化监听器
        :param event_queue: 用于传递鼠标事件的队列
        """
        super().__init__(daemon=True)
        self.event_queue = event_queue  # 事件队列
        self.running = True  # 线程运行标志
        # 初始化键盘监听器，监听F11按键
        self.keyboard_listener = keyboard.Listener(on_press=self.on_key_press)
        self.keyboard_listener.start()
    
    def on_key_press(self, key):
        """键盘按键回调函数，处理F10、F11和F12按键"""
        try:
            if key == keyboard.Key.f10:
                # 当按下F10时，记录当前鼠标位置
                x, y = pyautogui.position()
                self.event_queue.put(MouseEvent(type='record', x=x, y=y))
            elif key == keyboard.Key.f11:
                # 当按下F11时，触发区域截图事件
                self.event_queue.put(MouseEvent(type='region_screenshot'))
            elif key == keyboard.Key.f12:
                # 当按下F12时，触发全屏截图事件
                self.event_queue.put(MouseEvent(type='full_screenshot'))
        except AttributeError:
            pass
        
    def run(self):
        """线程主循环，持续获取鼠标位置"""
        while self.running:
            # 获取当前鼠标位置并放入事件队列
            x, y = pyautogui.position()
            self.event_queue.put(MouseEvent(type='move', x=x, y=y))
            # 每0.1秒更新一次
            threading.Event().wait(0.1)

class MouseCoordinatesTracker:
    """鼠标坐标跟踪器主界面"""
    def __init__(self, root):
        """
        初始化跟踪器界面
        :param root: tkinter根窗口
        """
        self.root = root
        self.root.title("鼠标坐标工具")
        self.root.geometry("300x150")
        self.root.attributes('-topmost', True)  # 窗口置顶
        
        # 坐标状态
        self.current_pos = (0, 0)  # 当前鼠标位置
        self.recorded_pos_x1 = (0, 0)  # 记录的位置x1
        self.recorded_pos_x2 = (0, 0)  # 记录的位置x2
        self.record_statu = 0  # 记录模式: 0-等待记录坐标x1 1-等待记录坐标x2 2-清空
        
        # 创建显示标签
        self.label = tk.Label(root, text="", 
                            font=('Arial', 12), justify='left')
        self.label.pack(pady=20)
        
        # 初始化事件队列和监听器
        self.event_queue = queue.Queue()
        self.listener = GlobalMouseListener(self.event_queue)
        self.listener.start()
        
        # 开始更新显示
        self.update_display()
    
    def minimize_window(self):
        """最小化程序窗口"""
        self.root.iconify()
        # 等待窗口完全最小化
        time.sleep(0.5)
        
    def restore_window(self):
        """恢复程序窗口"""
        self.root.deiconify()
        self.root.attributes('-topmost', True)
        
    def take_screenshot(self, screenshot_type):
        """执行截图操作"""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        
        if screenshot_type == 'region_screenshot':
            if self.recorded_pos_x1 != (0, 0) and self.recorded_pos_x2 != (0, 0):
                # 生成区域截图文件名
                filename = f"区域截图_{timestamp}_{self.recorded_pos_x1[0]}_{self.recorded_pos_x1[1]}_{self.recorded_pos_x2[0]}_{self.recorded_pos_x2[1]}.png"
                
                # 使用x1和x2作为对角点计算区域
                x1, y1 = self.recorded_pos_x1
                x2, y2 = self.recorded_pos_x2
                
                # 计算区域坐标和尺寸
                left = x1 if x1 < x2 else x2
                top = y1 if y1 < y2 else y2
                width = abs(x1 - x2)
                height = abs(y1 - y2)
                
                # 截取指定区域
                pyautogui.screenshot(filename, region=(left, top, width, height))
        elif screenshot_type == 'full_screenshot':
            # 生成全屏截图文件名
            filename = f"全屏截图_{timestamp}.png"
            try:
                # 最小化窗口
                self.minimize_window()
                # 截取整个屏幕
                pyautogui.screenshot(filename)
            finally:
                # 确保窗口恢复
                self.restore_window()
    
    def update_display(self):
        """更新界面显示"""
        try:
            # 处理所有待处理的事件
            while True:
                event = self.event_queue.get_nowait()
                match event.type:
                    case 'move':
                        # 更新当前鼠标位置
                        self.current_pos = (event.x, event.y)
                    case 'record':
                        # 处理记录事件
                        if self.recorded_pos_x1 == (0, 0):
                            # 记录第一个点
                            self.recorded_pos_x1 = (event.x, event.y)
                            self.record_statu = 1
                        elif self.recorded_pos_x2 == (0, 0):
                            # 记录第二个点
                            self.recorded_pos_x2 = (event.x, event.y)
                            self.record_statu = 2
                        else:
                            # 清空记录
                            self.recorded_pos_x1 = (0, 0)
                            self.recorded_pos_x2 = (0, 0)
                            self.record_statu = 0
                    case 'region_screenshot':
                        # 处理区域截图事件
                        self.take_screenshot('region_screenshot')
                    case 'full_screenshot':
                        # 处理全屏截图事件
                        self.take_screenshot('full_screenshot')
        except queue.Empty:
            pass
            
        # 更新标签文本
        mode_text = ["F10记录坐标1", "F10记录坐标2", "F10清空记录\nF11截取区域\nF12截取屏幕"]
        self.label.config(text=f"实时坐标: {self.current_pos}\n"
                               f"F12截取全屏\n"
                               f"\n"
                               f"{mode_text[self.record_statu]}\n"
                               f"记录坐标x1: {self.recorded_pos_x1}\n"
                               f"记录坐标x2: {self.recorded_pos_x2}")
        # 100ms后再次更新
        self.root.after(100, self.update_display)

if __name__ == "__main__":
    """程序入口"""
    root = tk.Tk()
    app = MouseCoordinatesTracker(root)
    root.mainloop()
