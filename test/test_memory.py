import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

if True:
    import app.utils.memory as memory


def test_get_code_block_base():
    # 一个标准的代码块，到ret结尾为止，其间不含任何jmp
    memory.get_code_block(
        "EnderLiliesSteam-Win64-Shipping.exe",
        "0x0061f2eb"
    )
    # if __name__ == "__main__":
    #     try:
    #         process_id = get_process_id("PlantsVsZombies.exe")
    #         address = get_mem_address(process_id, [0x6BC410, 0, 0x768, 0x5560])
    #     except Exception as e:
    #         print(f"错误: {str(e)}")

    #     address = 0x008AF815
    #     machine_code = get_memory_bytes(
    #         process_id, address, 15)  # 32位x86架构，一条指令最长15字节
    #     machine_code_len = len(machine_code)
    #     print(f"机器码长度: {machine_code_len}")
    #     killkiss = compilation.disassemble_code(address, machine_code)

    #     # 008AF800

    #     # get_code_block 测试
    #     game_address =


def test_get_near_empty_code_sequence():
    # 应该会搜索到 7FF692768816

    process_id = memory.get_process_id("EnderLiliesSteam-Win64-Shipping.exe")
    address = memory.get_mem_address(process_id, [0xCA8A80])

    memory.get_near_empty_code_sequence(
        "EnderLiliesSteam-Win64-Shipping.exe",
        address,
        4
    )


def test_get_process_memory_range():
    id = memory.get_process_id("EnderLiliesSteam-Win64-Shipping.exe")
    result = memory.get_process_memory_range(
        id)
    return result


if __name__ == "__main__":
    pass
    # test_get_code_block_base()
    # test_get_near_empty_code_sequence()

    # memory_space = test_get_process_memory_range()
    # print(memory_space)
