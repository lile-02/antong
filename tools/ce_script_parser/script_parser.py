import re
import os
import json


def convert_ce_to_keystone_string(script_text: str) -> str:
    """
    将 Cheat Engine 自动汇编脚本的核心注入代码转换为 Keystone 兼容的汇编字符串。

    此函数专门为与外部编译逻辑（如您提供的 compilation.py）集成而设计。

    该函数会:
    1. 提取 [ENABLE] 区块中的代码。
    2. 自动定位由 `alloc` 指令定义的代码洞 (code cave)。
    3. 提取代码洞内的所有汇编指令。
    4. 将 CE 的 'label(name)' 语法转换为标准的 'name:' 语法。
    5. 智能移除最终用于跳回原程序的 `jmp return` 或类似指令，因为这通常由注入逻辑动态生成。
    6. 清理所有注释和 CE 特有的运行时函数。

    Args:
        script_text: 包含CE自动汇编脚本的多行字符串。

    Returns:
        一个清理过的、可由 Keystone 直接汇编的、多行的汇编代码字符串。

    Raises:
        ValueError: 如果脚本格式不正确（例如，缺少关键的CE指令或区块）。
    """
    # --- 1. 预处理和提取 [ENABLE] 区块 ---
    try:
        # 使用非贪婪匹配和 DOTALL 标志来正确处理多行
        enable_section_str = re.search(
            r'\[ENABLE\](.*?)\[DISABLE\]',
            script_text,
            re.DOTALL
        ).group(1)
    except AttributeError:
        raise ValueError("脚本必须包含 [ENABLE] 和 [DISABLE] 区块。")

    # --- 2. 查找关键符号以定位代码 ---
    alloc_match = re.search(
        r'alloc\((.+?),', enable_section_str, re.IGNORECASE)
    # 查找用于跳回的标签，通常是 'return', 'originalcode', 或 'exit'
    return_label_match = re.search(
        r'label\((return|originalcode|exit)\)', enable_section_str, re.IGNORECASE)

    if not alloc_match:
        raise ValueError("在 [ENABLE] 区块中未找到 'alloc' 指令来定义代码洞。")

    cave_symbol = alloc_match.group(1).strip()
    return_label = return_label_match.group(
        1).strip() if return_label_match else None

    # --- 3. 提取代码洞内的代码块 ---
    # 代码洞从 'cave_symbol:' 开始，到脚本中下一个主要符号或区块末尾结束
    cave_code_match = re.search(
        rf'{re.escape(cave_symbol)}:(.*)',
        enable_section_str,
        re.DOTALL | re.IGNORECASE
    )
    if not cave_code_match:
        raise ValueError(f"无法找到或解析符号 '{cave_symbol}:' 定义的代码洞。")

    # 我们只关心代码洞内的逻辑
    code_block_lines = cave_code_match.group(1).splitlines()

    # --- 4. 清理和转换代码 ---
    clean_lines = []
    # 查找注入点符号，以确定代码洞的边界
    injection_symbol_match = re.search(
        r'aobscanmodule\((.+?),', enable_section_str, re.IGNORECASE)
    injection_symbol = injection_symbol_match.group(
        1).strip() if injection_symbol_match else None

    for line in code_block_lines:
        line = line.split('//')[0].strip()
        if not line:
            continue
        # 如果找到了注入点符号，就停止解析，因为代码洞到此结束
        if injection_symbol and line.lower().startswith(injection_symbol.lower() + ':'):
            break
        # 转换 label(name) 语法
        line = re.sub(r'label\((.+?)\)', r'\1:', line)
        clean_lines.append(line)

    # 去除结尾的 jmp return 指令
    if return_label and clean_lines[-1].lower().startswith('jmp '):
        clean_lines = clean_lines[:-1]
    return "\n".join(clean_lines)


if __name__ == '__main__':
    work_path = "tools/ce_script_parser"
    input_path = f"{work_path}/input"
    output_path = f"{work_path}/output"

    # 创建文件夹
    os.makedirs(input_path, exist_ok=True)
    os.makedirs(output_path, exist_ok=True)

    # 遍历input文件夹下的所有文件夹，保存为list
    input_dirs = [f.path for f in os.scandir(input_path) if f.is_dir()]

    for input_dir in input_dirs:
        # 读取文件
        output_tmp = f"{output_path}/{os.path.basename(input_dir)}"

        output_file = open(f"{output_tmp}.json", 'w', encoding='utf-8')

        print(f"正在处理 {input_dir}...")
        for i in os.listdir(input_dir):
            if i.endswith(".txt"):
                with open(os.path.join(input_dir, i), 'r', encoding='utf-8') as f:
                    script_text = f.read()
                    # 转换为 Keystone 兼容的汇编字符串
                    print(f"正在转换 {i}...")
                    try:
                        keystone_string = convert_ce_to_keystone_string(
                            script_text)
                    except ValueError as e:
                        print(f"转换失败: {e}")
                        continue
                # 保存到output文件夹
                output_file.write(json.dumps(
                    {i: keystone_string}, ensure_ascii=False))
                output_file.write('\n')
        output_file.close()
