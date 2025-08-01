import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))


print(sys.path)

# if __name__ == '__main__':
#     # 测试代码类型判断功能
#     print(is_assembly_or_machine_code("mov eax, 1"))  # 应该输出 assembly
#     print(is_assembly_or_machine_code("B8 01 00 00 00"))  # 应该输出 machine_code
#     example_memory = bytearray([
#         0xB8, 0x01, 0x00, 0x00, 0x00,   # mov eax, 1
#         0xC3,                           # ret
#         0x55,                           # push ebp
#         0x89, 0xE5                      # mov ebp, esp
#     ])
#     print(is_assembly_or_machine_code(example_memory))  # 应该输出 machine_code
