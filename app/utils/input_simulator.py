"""
键盘和鼠标输入模拟器
"""
import time
from typing import Union, Tuple

try:
    import pyautogui
    from pynput import keyboard, mouse
except ImportError:
    raise ImportError(
        "Required packages not found. Please install pyautogui and pynput first.")

from app.utils.log import LOG, log_decorator


class InputSimulator:
    def __init__(self, fail_safe: bool = False):
        """
        初始化输入模拟器

        Args:
            fail_safe: 启用安全保护功能(移动鼠标到角落可中止)
        """
        pyautogui.FAILSAFE = fail_safe  # 默认禁用安全保护
        self.keyboard_controller = keyboard.Controller()
        self.mouse_controller = mouse.Controller()

    @log_decorator(".utils.input_simulator.InputSimulator.")
    def key_press(self, key: str, presses: int = 1, interval: float = 0.1):
        """
        按下按键一次或多次

        Args:
            key: 要按下的键(如'a','enter','ctrl')
            presses: 按键次数
            interval: 按键间隔时间(秒)
        """
        pyautogui.press(key, presses=presses, interval=interval)

    @log_decorator(".utils.input_simulator.InputSimulator.")
    def key_down(self, key: str):
        """按住按键不放"""
        pyautogui.keyDown(key)

    @log_decorator(".utils.input_simulator.InputSimulator.")
    def key_up(self, key: str):
        """释放按键"""
        pyautogui.keyUp(key)

    @log_decorator(".utils.input_simulator.InputSimulator.")
    def hotkey(self, *keys: str):
        """
        按下组合键

        Args:
            *keys: 要按下的键序列(如'ctrl','shift','esc')
        """
        pyautogui.hotkey(*keys)

    @log_decorator(".utils.input_simulator.InputSimulator.")
    def write(self, text: str, interval: float = 0.1):
        """
        输入文本字符串

        Args:
            text: 要输入的文本
            interval: 按键间隔时间(秒)
        """
        pyautogui.write(text, interval=interval)

    # 鼠标操作
    @log_decorator(".utils.input_simulator.InputSimulator.")
    def move_to(self, x: int, y: int, duration: float = 0.1):
        """
        移动鼠标到指定坐标

        Args:
            x: X坐标
            y: Y坐标
            duration: 移动所需时间(秒)
        """
        pyautogui.moveTo(x, y, duration=duration)

    @log_decorator(".utils.input_simulator.InputSimulator.")
    def move_rel(self, x: int, y: int, duration: float = 0.1):
        """
        相对当前位置移动鼠标

        Args:
            x: X轴移动像素数
            y: Y轴移动像素数
            duration: 移动所需时间(秒)
        """
        pyautogui.moveRel(x, y, duration=duration)

    @log_decorator(".utils.input_simulator.InputSimulator.")
    def click(self, x: int = None, y: int = None,
              button: str = 'left', clicks: int = 1, interval: float = 0.1):
        """
        执行鼠标点击

        Args:
            x: X坐标(None表示当前位置)
            y: Y坐标(None表示当前位置)
            button: 'left','right'或'middle'
            clicks: 点击次数
            interval: 点击间隔时间(秒)
        """
        if x is not None and y is not None:
            while not pyautogui.position() == (x, y):
                LOG.debug(f"鼠标位置不正确({pyautogui.position()})，正在尝试移动至{x, y}")
                # 检测鼠标位置是否到位，防止点击失败
                self.move_to(x, y)
                time.sleep(0.1)
        pyautogui.click(button=button, clicks=clicks, interval=interval)

    @log_decorator(".utils.input_simulator.InputSimulator.")
    def drag_to(self, x: int, y: int, duration: float = 0.1, button: str = 'left'):
        """
        按住鼠标按键拖动到指定坐标

        Args:
            x: X坐标
            y: Y坐标
            duration: 拖动所需时间(秒)
            button: 'left','right'或'middle'
        """
        pyautogui.dragTo(x, y, duration=duration, button=button)

    @log_decorator(".utils.input_simulator.InputSimulator.")
    def scroll(self, clicks: int):
        """
        滚动鼠标滚轮

        Args:
            clicks: 正数向上滚动，负数向下滚动
        """
        self.mouse_controller.scroll(0, clicks)

    # 实用功能
    @log_decorator(".utils.input_simulator.InputSimulator.")
    def get_position(self) -> Tuple[int, int]:
        """获取当前鼠标位置"""
        return pyautogui.position()

    @log_decorator(".utils.input_simulator.InputSimulator.")
    def get_screen_size(self) -> Tuple[int, int]:
        """获取屏幕尺寸"""
        return pyautogui.size()

    @log_decorator(".utils.input_simulator.InputSimulator.")
    def wait(self, seconds: float):
        """等待指定时间"""
        time.sleep(seconds)
