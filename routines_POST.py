import tkinter as tk
from tkinter import messagebox
import requests

ip = "127.0.0.1"
port = 8906

injection_json = {
    "id": "LockSun",
    "process_name": "PlantsVsZombies.exe",
    "bit": "32",
    "address": "0x8af800",
    "injection_code": ["mov dword ptr [edi + 0x5560], 1000",  
                       "nop",
                       "nop",
                       "nop"],
    # "restore_code": ["nop",
    #                  "nop",]
}

def send_post_request():
    url = f"http://{ip}:{port}/game_helper/injection"
    try:
        post = requests.post(url, json=injection_json)
        messagebox.showinfo("响应", post.text)
    except Exception as e:
        messagebox.showerror("错误", f"请求失败: {str(e)}")

# 创建主窗口
root = tk.Tk()
root.title("POST请求工具")
root.attributes('-topmost', True)  # 设置窗口置顶

# 添加按钮
btn = tk.Button(root, text="发送POST请求", command=send_post_request)
btn.pack(pady=20)

# 运行主循环
root.mainloop()
