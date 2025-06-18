import tkinter as tk
from tkinter import messagebox
import requests
import json

from app.models.game_helper import *

ip = "127.0.0.1"
port = 8906

pvz_json = json.load(open("./routines_POST_32.json", "r", encoding="utf-8"))
print(pvz_json)

pvz_id = "mod_LockSun"
pvz_LockSun = mode_injection(
    id=pvz_id,
    process_name=pvz_json["process_name"],
    bit=pvz_json["bit"],
    address=pvz_json["modifications"][pvz_id]["address"],
    injection_code=pvz_json["modifications"][pvz_id]["injection_code"]
).model_dump()

endlilys_json = json.load(
    open("./routines_POST_64.json", "r", encoding="utf-8"))

endlilys_id = "mod_UnlimitedDazhao"
endlilys_unlimited_dazhao = mode_injection(
    id=endlilys_id,
    process_name=endlilys_json["process_name"],
    bit=endlilys_json["bit"],
    address=endlilys_json["modifications"][endlilys_id]["address"],
    injection_code=endlilys_json["modifications"][endlilys_id]["injection_code"]
).model_dump()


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
btn_pvz_1 = tk.Button(root, text="【植物大战僵尸杂交版2.7】锁定9999阳光",
                      command=lambda: send_post_request(pvz_LockSun))
btn_pvz_1.pack(pady=20)

btn_endlilys = tk.Button(root, text="【终焉之莉莉】无限大招",
                         command=lambda: send_post_request(endlilys_unlimited_dazhao))
btn_endlilys.pack(pady=20)

# 运行主循环
root.mainloop()
