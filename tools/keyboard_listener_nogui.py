import time
import os
import queue
import pygame
from pynput import keyboard, mouse
from threading import Thread
from collections import deque
import logging

time_now = time.strftime("%Y-%m-%d_%H-%M-%S")
os.makedirs("./log", exist_ok=True)

logging.basicConfig(
    filename=f"./log/{time_now}_keyboard_listener.txt",
    level=logging.DEBUG, 
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)
log = logging.getLogger()

class InputListener:
    def __init__(self):
        self.records = deque(maxlen=100)
        self.pressed_keys = set()
        self.event_queue = queue.Queue()
        self.running = True
        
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
        
        # 启动事件处理线程
        self.process_thread = Thread(target=self.process_events)
        self.process_thread.daemon = True
        self.process_thread.start()

    def start_joystick_listener(self):
        """启动后台手柄监听"""
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.JOYBUTTONDOWN:
                    button_name = f"手柄按钮{event.button}"
                    record = f"手柄按下: {button_name}"
                    print(record)
                    log.debug(record)
                elif event.type == pygame.JOYBUTTONUP:
                    button_name = f"手柄按钮{event.button}"
                    record = f"手柄释放: {button_name}"
                    print(record)
                    log.debug(record)
                elif event.type == pygame.JOYAXISMOTION:
                    axis_name = f"手柄轴{event.axis}"
                    value = round(event.value, 2)
                    record = f"手柄轴移动: {axis_name} = {value}"
                    print(record)
                    log.debug(record)
                elif event.type == pygame.JOYHATMOTION:
                    hat_name = f"手柄方向键{event.hat}"
                    value = event.value
                    record = f"手柄方向键: {hat_name} = {value}"
                    print(record)
                    log.debug(record)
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
        record = f"键盘按下: {key_name}"
        print(record)
        log.debug(record)
        
    def on_key_release(self, key):
        """处理按键释放事件"""
        try:
            key_name = key.char
        except AttributeError:
            key_name = str(key).replace('Key.', '')
            
        if key_name in self.pressed_keys:
            self.pressed_keys.remove(key_name)
            record = f"键盘释放: {key_name}"
            print(record)
            log.debug(record)
            
    def on_mouse_click(self, x, y, button, pressed):
        """处理鼠标点击事件"""
        button_name = str(button).replace('Button.', '')
        action = "按下" if pressed else "释放"
        record = f"鼠标{action}: {button_name} ({x}, {y})"
        print(record)
        log.debug(record)
            
    def on_mouse_scroll(self, x, y, dx, dy):
        """处理鼠标滚轮事件"""
        direction = "上" if dy > 0 else "下"
        record = f"鼠标滚轮: {direction} ({x}, {y})"
        print(record)
        log.debug(record)
        
    def process_events(self):
        """处理事件队列"""
        while self.running:
            time.sleep(0.1)
            
    def stop(self):
        """停止监听"""
        self.running = False
        pygame.quit()

if __name__ == '__main__':
    listener = InputListener()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        listener.stop()
        print("\n监听器已停止")
