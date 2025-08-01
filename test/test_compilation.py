import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))


# if __name__ == "__main__":
#     example_memory = bytearray([
#         0xB8, 0x01, 0x00, 0x00, 0x00,   # mov eax, 1
#         0xC3,                           # ret
#         0x55,                           # push ebp
#         0x89, 0xE5                      # mov ebp, esp
#     ])

#     try:
#         nop_code = assemble_code("nop")
#         print(f"nop指令编码结果: {list(nop_code)}")
#     except KsError as e:
#         print(f"汇编nop指令错误: {e}")

#     start_addr = 0
#     try:
#         code = disassemble_code(start_addr, example_memory)
#         print(code)
#     except CsError as e:
#         print(f"反汇编错误: {e}")
