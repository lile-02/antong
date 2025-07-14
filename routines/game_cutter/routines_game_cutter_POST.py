import json
import requests
import sys
from pathlib import Path
from typing import Dict, Any

# 重定向工作目录到.exe所在目录或脚本所在目录
import os

if getattr(sys, 'frozen', False):
    os.chdir(os.path.dirname(sys.executable))
else:
    os.chdir(os.path.dirname(__file__))

# 配置
post_url = "http://127.0.0.1:8906/game_cutter/begin_game_cut"
json_path = Path(os.path.dirname(sys.executable)).parent / "routines_game_cutter_POST.json" if getattr(
    sys, 'frozen', False) else Path(__file__).parent / "routines_game_cutter_POST.json"
headers = {"Content-Type": "application/json"}


def load_payload() -> Dict[str, Any]:
    """加载JSON payload"""
    # 尝试多个可能的文件位置
    possible_paths = [
        json_path,  # 主路径(根据是否编译选择)
        Path(os.path.dirname(sys.executable)).parent / "routines" /
        "game_cutter" / "routines_game_cutter_POST.json",  # 编译后的标准路径
        Path(__file__).parent.parent.parent / "routines" /
        "game_cutter" / "routines_game_cutter_POST.json",  # 源代码路径
        Path("routines_game_cutter_POST.json")  # 当前工作目录
    ]

    for path in possible_paths:
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            continue

    raise FileNotFoundError(
        f"无法找到routines_game_cutter_POST.json文件。尝试了以下位置:\n"
        f"1. {possible_paths[0]}\n"
        f"2. {possible_paths[1]}\n"
        f"3. {possible_paths[2]}\n"
        f"4. {possible_paths[3]}"
    )


def send_request(payload: Dict[str, Any]) -> Dict[str, Any]:
    """发送POST请求"""
    try:
        response = requests.post(
            post_url,
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"请求失败: {str(e)}")
        return {"error": str(e)}


def main():
    """主函数"""
    print(f"正在加载payload文件: {json_path}")
    payload = load_payload()

    print("发送POST请求...")
    result = send_request(payload)

    print("请求结果:")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
