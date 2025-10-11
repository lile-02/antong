
from typing import Dict, List
import json
import requests
from tkinter import messagebox
import tkinter as tk
import sys
from pathlib import Path
import time
import os
import hashlib
import shutil

from typing import Optional
from pydantic import BaseModel, Field

# 全局路径配置
base_dir = Path(os.path.dirname(os.path.abspath(__file__)))
if getattr(sys, 'frozen', False):
    base_dir = Path(os.path.dirname(sys.executable))

sys.path.append(str(Path(__file__).parent.parent.parent))

try:
    pass
    # from app.AtGameHelper.models.game_helper import *
except:
    pass


class mode_injection(BaseModel):  # 注入/还原
    id: str = Field(description="外部关联ID：（实际使用md5，这里简化）（组内）唯一标识符",
                    example="lock_sun_999")
    process_name: str = Field(
        description="进程名：同一个进程会被认为是同一组", example="PlantsVsZombies.exe")
    bit: str = Field(description="程序位数", example="32")
    module: str = Field(description="注入点所在的模块名", example="PlantsVsZombies.exe")
    offset: str = Field(description="模块内部偏移", example="0x1000")
    aob_code: Optional[str] | None = Field(
        description="注入点特征码。不做搜索功能，仅用于验证注入点是否正确。", example="8B 81 FC 00 00 00 C3")
    # address: str = Field(description="16进制地址/字节数组", example="0x8af800")
    # override_mode: bool = Field(
    #     description="覆写模式：如果True则直接覆盖原码，不另外设置内存空间和跳转", example=False)
    injection_code: list[str] = Field(description="注入的汇编码或机器码，一条指令为一个元素。机器码同样是一条指令一个元素", example=[
        "mov dword ptr [edi + 0x5560], 1000",
        "nop",
        "nop",
        "nop",
        "↓机器码表达",
        "c78760550000e8030000",
        "90",
        "90",
        "90"],)
    restore_code: list[str] = Field(
        description="还原的汇编码或机器码，一条指令为一个元素,同injection_code")
    # end_jmp: Optional[EndJmpModel] | None = Field(
    #     description="（可选）（如果restore_code不为空则必填）注入尾部的汇编指令（address是原来的码的地址，code一般填写一个完整的jmp 0x000000，即原来的码jmp去的地址）。单独写成一个字段是为了防止遗忘。", default=EndJmpModel())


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


def get_cheat_files() -> List[tuple]:
    """获取cheat_list目录下所有JSON文件，返回(显示名称, 文件路径)"""
    try:
        cheat_dir = base_dir / "cheat_list"
        print(f"查找目录: {cheat_dir}")  # 调试输出

        # 确保目录存在
        if not cheat_dir.exists():
            print("目录不存在，尝试创建...")
            os.makedirs(cheat_dir, exist_ok=True)
            return []

        files = list(cheat_dir.glob("*.json"))
        print(f"找到文件: {files}")  # 调试输出

        if not files:
            print("目录下没有JSON文件")
            return []

        return [(f.stem, str(f.absolute())) for f in files]  # 使用绝对路径
    except Exception as e:
        print(f"获取cheat_list文件失败: {str(e)}")
        return []


def generate_md5_key(name: str, process_name: str) -> str:
    """根据name和process_name生成MD5 key"""
    combined = f"{name}{process_name}".encode('utf-8')
    return hashlib.md5(combined).hexdigest()


def convert_to_md5_keys(json_path: str):
    """将JSON文件中的modifications key转换为MD5"""
    try:
        print(f"原始路径: {json_path}")  # 调试输出

        # 处理路径：确保在cheat_list目录下
        if not Path(json_path).is_absolute():
            # 如果是相对路径，基于cheat_list目录
            json_path = str((base_dir / "cheat_list" / json_path).absolute())

        # 确保路径有.json后缀
        json_path = str(Path(json_path).with_suffix('.json'))
        print(f"处理后路径: {json_path}")  # 调试输出

        # 验证文件是否存在
        if not Path(json_path).exists():
            messagebox.showerror("错误",
                                 f"文件不存在: {json_path}\n"
                                 f"请确保文件位于: {base_dir / 'cheat_list'}")
            return False

        print(f"正在读取文件: {json_path}")  # 调试输出
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f"文件读取成功，共找到 {len(data['modifications'])} 个修改项")  # 调试输出

        new_modifications = {}
        for key, value in data["modifications"].items():
            new_key = generate_md5_key(value["name"], data["process_name"])
            new_modifications[new_key] = value

        data["modifications"] = new_modifications

        # 创建备份文件
        backup_path = json_path.replace('.json', '_backup.json')
        shutil.copy2(json_path, backup_path)

        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

        messagebox.showinfo("成功", "MD5转换完成，已创建备份文件")
        return True
    except Exception as e:
        messagebox.showerror("错误", f"转换失败: {str(e)}")
        return False


def create_mod_buttons(root: tk.Tk, json_data: Dict, modifications: List[Dict]):
    """创建修改项按钮"""
    for widget in root.winfo_children():
        if isinstance(widget, tk.Button) and widget["text"] not in ["重新加载", "转换为MD5"]:
            widget.destroy()

    for mod in modifications:
        payload = create_injection_payload(json_data, mod["id"], mod)
        btn = tk.Button(
            root,
            text=mod["name"],
            command=lambda p=payload: send_post_request(p)
        )
        btn.pack(pady=5)


def reload_json(root: tk.Tk, file_path: str):
    """重新加载JSON文件并更新界面"""
    try:
        json_data = json.load(open(file_path, "r", encoding="utf-8"))
        modifications = load_modifications(file_path)
        root.title(f"{json_data['process_name']} 修改工具")
        create_mod_buttons(root, json_data, modifications)
    except Exception as e:
        messagebox.showerror("错误", f"加载失败: {str(e)}")


def create_gui(initial_file: str):
    """创建GUI界面"""
    root = tk.Tk()
    root.title("游戏修改工具")
    root.attributes('-topmost', True)

    # 获取所有JSON文件
    cheat_files = get_cheat_files()
    if not cheat_files:
        messagebox.showerror("错误", "未找到任何JSON文件")
        return

    # 创建下拉列表
    display_names = [name for name, _ in cheat_files]
    file_paths = {name: path for name, path in cheat_files}

    # 设置初始选中项
    initial_name = next(
        (name for name, path in cheat_files if path == initial_file), cheat_files[0][0])
    json_var = tk.StringVar(value=initial_name)

    # 重载函数
    def do_reload(*args):
        selected_name = json_var.get()
        reload_json(root, file_paths[selected_name])

    # 下拉列表变化时自动重载
    json_var.trace_add("write", do_reload)

    option_menu = tk.OptionMenu(root, json_var, *display_names)
    option_menu.pack(pady=10)

    # 重新加载按钮
    reload_btn = tk.Button(
        root,
        text="重新加载",
        command=do_reload
    )
    reload_btn.pack(pady=5)

    # MD5转换按钮 (只创建一次)
    md5_btn = tk.Button(
        root,
        text="转换为MD5",
        command=lambda: convert_to_md5_keys(json_var.get())
    )
    md5_btn.pack(pady=5)

    # 初始加载
    do_reload()
    root.mainloop()


# 主程序
if __name__ == "__main__":
    cheat_files = get_cheat_files()
    initial_json = cheat_files[0] if cheat_files else "./routines/game_helper/routines_POST_64.json"
    create_gui(initial_json)

'''
pyinstaller --onefile --add-data "routines/game_helper/cheat_list;cheat_list" --hidden-import "app.AtGameHelper.models.game_helper" --name "routines_game_helper" --distpath "./dist" --workpath "./build" --specpath "./" routines/game_helper/routines_game_helper.py
'''
