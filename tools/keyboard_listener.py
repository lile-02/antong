import tkinter as tk
import tkinter.font
import time
import os
import queue
import pygame
from pynput import keyboard, mouse
from threading import Thread
from collections import deque

import logging

time_now = time.strftime("%Y-%m-%d_%H-%M-%S")
# 创建日志文件
os.makedirs("./log", exist_ok=True)

logging.basicConfig(filename=f"./log/{time_now}_keyboard_listener.txt", level=logging.DEBUG,
                    format='%(asctime)s - %(levelname)s - %(message)s', encoding='utf-8')
# 保存日志到文件

log = logging.getLogger()


class InputListener:
    def __init__(self):
        # 创建tkinter界面
        self.root = tk.Tk()
        self.root.title("按键测试器")
        # self.root.attributes('-topmost', True)

        self.text = tk.Text(self.root, height=10, width=50)
        self.text.pack(padx=10, pady=10)

        # 计算文本框可显示行数
        font = tk.font.Font(font=self.text['font'])
        line_height = font.metrics('linespace')  # 获取行高
        padding = 2  # 上下边距
        self.max_records = (10 * line_height - padding) // line_height
        self.records = deque(maxlen=self.max_records)
        self.pressed_keys = set()
        self.event_queue = queue.Queue()

        # 初始化pygame手柄支持
        pygame.init()
        pygame.joystick.init()
        self.joystick = None

        # 检测并初始化手柄
        if pygame.joystick.get_count() > 0:
            self.joystick = pygame.joystick.Joystick(0)
            self.joystick.init()
            # 启动手柄监听线程
            self.joystick_thread = Thread(target=self.start_joystick_listener)
            self.joystick_thread.daemon = True
            self.joystick_thread.start()

        # 启动键盘监听线程
        self.keyboard_thread = Thread(target=self.start_keyboard_listener)
        self.keyboard_thread.daemon = True
        self.keyboard_thread.start()

        # 启动鼠标监听线程
        self.mouse_thread = Thread(target=self.start_mouse_listener)
        self.mouse_thread.daemon = True
        self.mouse_thread.start()

        # 定时检查事件队列
        self.root.after(100, self.process_events)

    def start_joystick_listener(self):
        """启动后台手柄监听"""
        while True:
            for event in pygame.event.get():
                if event.type == pygame.JOYBUTTONDOWN:
                    button_name = f"手柄按钮{event.button}"
                    timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
                    record = f"[{timestamp}] 手柄按下: {button_name}"
                    log.debug(record)
                    self.event_queue.put(record)
                elif event.type == pygame.JOYBUTTONUP:
                    button_name = f"手柄按钮{event.button}"
                    timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
                    record = f"[{timestamp}] 手柄释放: {button_name}"
                    log.debug(record)
                    self.event_queue.put(record)
                elif event.type == pygame.JOYAXISMOTION:
                    axis_name = f"手柄轴{event.axis}"
                    value = round(event.value, 2)
                    timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
                    record = f"[{timestamp}] 手柄轴移动: {axis_name} = {value}"
                    log.debug(record)
                    self.event_queue.put(record)
                elif event.type == pygame.JOYHATMOTION:
                    hat_name = f"手柄方向键{event.hat}"
                    value = event.value
                    timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
                    record = f"[{timestamp}] 手柄方向键: {hat_name} = {value}"
                    log.debug(record)
                    self.event_queue.put(record)
            time.sleep(0.01)

    def start_keyboard_listener(self):
        """启动后台键盘监听"""
        with keyboard.Listener(
            on_press=self.on_key_press,
            on_release=self.on_key_release
        ) as listener:
            listener.join()

    def start_mouse_listener(self):
        """启动后台鼠标监听"""
        with mouse.Listener(
            on_click=self.on_mouse_click,
            on_scroll=self.on_mouse_scroll
        ) as listener:
            listener.join()

    def on_key_press(self, key):
        """处理按键按下事件"""
        try:
            key_name = key.char
        except AttributeError:
            key_name = str(key).replace('Key.', '')

        self.pressed_keys.add(key_name)
        self.log_input_events()

    def on_key_release(self, key):
        """处理按键释放事件"""
        try:
            key_name = key.char
        except AttributeError:
            key_name = str(key).replace('Key.', '')

        if key_name in self.pressed_keys:
            self.pressed_keys.remove(key_name)

    def on_mouse_click(self, x, y, button, pressed):
        """处理鼠标点击事件"""
        if pressed:
            button_name = str(button).replace('Button.', '')
            timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
            record = f"[{timestamp}] 鼠标点击: {button_name} ({x}, {y})"
            log.debug(record)
            self.event_queue.put(record)

    def on_mouse_scroll(self, x, y, dx, dy):
        """处理鼠标滚轮事件"""
        direction = "上" if dy > 0 else "下"
        timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
        record = f"[{timestamp}] 鼠标滚轮: {direction} ({x}, {y})"
        log.debug(record)
        self.event_queue.put(record)

    def log_input_events(self):
        """记录所有输入事件"""
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

        # 记录组合键
        if len(self.pressed_keys) > 1:
            combo = '+'.join(sorted(self.pressed_keys))
            record = f"[{timestamp}] 组合键: {combo}"
            log.debug(record)
            self.event_queue.put(record)
        # 记录单键
        elif len(self.pressed_keys) == 1:
            key = next(iter(self.pressed_keys))
            record = f"[{timestamp}] 单键: {key}"
            log.debug(record)
            self.event_queue.put(record)

    def process_events(self):
        """处理事件队列并更新界面"""
        while not self.event_queue.empty():
            record = self.event_queue.get()
            self.records.append(record)
            self.update_display()

        self.root.after(100, self.process_events)

    def update_display(self):
        """更新界面显示"""
        self.text.delete(1.0, tk.END)
        self.text.insert(tk.END, "\n".join(self.records))

    def run(self):
        """运行主循环"""
        self.root.mainloop()


if __name__ == '__main__':
    listener = InputListener()
    listener.run()
