
from typing import Dict, List
import json
import requests
from tkinter import messagebox
import tkinter as tk
import sys
from pathlib import Path
import time

sys.path.append(str(Path(__file__).parent.parent.parent))


if True:
    from app.models.game_helper import *

ip = "127.0.0.1"
port = 8906


def load_modifications(json_path: str) -> List[Dict]:
    """加载JSON文件并返回排序后的修改项列表"""
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 过滤掉hidden为true的修改项并按index排序
    modifications = [
        {"id": mod_id, **mod_data}
        for mod_id, mod_data in data["modifications"].items()
    ]
    return modifications


def create_injection_payload(json_data: Dict, mod_id: str, mod_data: Dict) -> Dict:
    """创建mode_injection实例并转换为字典"""
    return mode_injection(
        id=mod_id,
        process_name=json_data["process_name"],
        bit=json_data["bit"],
        injection_code=mod_data["injection_code"],
        restore_code=mod_data["restore_code"],
        module=mod_data["module"],
        offset=mod_data["offset"],
        aob_code=mod_data["aob_code"]
    ).model_dump()


def send_post_request(payload: Dict):
    """发送POST请求到服务器"""
    url = f"http://{ip}:{port}/game_helper/injection"
    try:
        response = requests.post(url, json=payload)
        messagebox.showinfo("响应", response.text)
    except Exception as e:
        messagebox.showerror("错误", f"请求失败: {str(e)}")


def create_gui(json_path: str):
    """创建GUI界面"""
    json_data = json.load(open(json_path, "r", encoding="utf-8"))
    modifications = load_modifications(json_path)

    root = tk.Tk()
    root.title(f"{json_data['process_name']} 修改工具")
    root.attributes('-topmost', True)

    for mod in modifications:
        payload = create_injection_payload(json_data, mod["id"], mod)
        btn = tk.Button(
            root,
            text=mod["name"],
            command=lambda p=payload: send_post_request(p)
        )
        btn.pack(pady=10)

    root.mainloop()


# 主程序
if __name__ == "__main__":
    # 可以根据需要加载不同的JSON文件
    create_gui("./routines/game_helper/routines_POST_64.json")
