import win32gui
import win32con

def find_window_by_process_name(process_name):
    """
    根据进程名查找窗口句柄
    :param process_name: 目标进程名
    :return: 窗口句柄或None
    """
    def callback(hwnd, extra):
        if win32gui.GetWindowText(hwnd) == process_name:
            extra.append(hwnd)
    
    windows = []
    win32gui.EnumWindows(callback, windows)
    return windows[0] if windows else None

def maximize_window(hwnd):
    """
    最大化指定窗口
    :param hwnd: 窗口句柄
    """
    win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)

if __name__ == '__main__':
    import sys
    if len(sys.argv) != 2:
        print("用法: python auto_max_window.py &lt;进程名&gt;")
        sys.exit(1)
    
    process_name = sys.argv[1]
    hwnd = find_window_by_process_name(process_name)
    
    if hwnd:
        maximize_window(hwnd)
        print(f"已最大化窗口: {process_name}")
    else:
        print(f"未找到进程名为 {process_name} 的窗口")
