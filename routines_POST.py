import tkinter as tk
from tkinter import messagebox
import requests

ip = "127.0.0.1"
port = 8906

pvz_LockSun = {
    "id": "mod_LockSun",
    "process_name": "PlantsVsZombies.exe",
    "bit": "32",
    "address": "0x8af800",
    "injection_code": ["mov dword ptr [edi + 0x5560], 6666",  
                       "nop",
                       "nop",
                       "nop"],
    # "restore_code": ["nop",
    #                  "nop",]
}

endlilys_unlimited_dazhao = {
    "id": "mod_UnlimitedDazhao",
    "process_name": "EnderLiliesSteam-Win64-Shipping.exe",
    "bit": "64",
    "address": "0x7FF62BBA8AB0",
    "injection_code": ["mov dword ptr [rcx + 0xFC], 0x64",
                       "mov eax, dword ptr [rcx + 0x000000FCh]"]
}

def send_post_request(payload):
    url = f"http://{ip}:{port}/game_helper/injection"
    try:
        post = requests.post(url, json=payload)
        messagebox.showinfo("响应", post.text)
    except Exception as e:
        messagebox.showerror("错误", f"请求失败: {str(e)}")

# 创建主窗口
root = tk.Tk()
root.title("POST请求工具")
root.attributes('-topmost', True)  # 设置窗口置顶

# 添加按钮
btn_pvz_1 = tk.Button(root, text="【植物大战僵尸杂交版2.7】锁定9999阳光", command=lambda: send_post_request(pvz_LockSun))
btn_pvz_1.pack(pady=20)

btn_endlilys = tk.Button(root, text="【终焉之莉莉】无限大招", command=lambda: send_post_request(endlilys_unlimited_dazhao))
btn_endlilys.pack(pady=20)

# 运行主循环
root.mainloop()
