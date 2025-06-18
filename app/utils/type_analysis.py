
try:
    from app.utils.log import LOG
except ModuleNotFoundError:
    from log import LOG

LOG.debug("类型分析模块导入")


def is_assembly_or_machine_code(code):
    '''
    判断输入代码是汇编代码还是机器码

    Args:
        code: 输入的代码，可以是字符串或字节数组

    Returns:
        str: "assembly" - 汇编代码
             "machine_code" - 机器码
             "unknown" - 无法确定类型
    '''
    if isinstance(code, (bytes, bytearray)):
        return "machine_code"

    if not isinstance(code, str):
        return "unknown"

    # 检查是否是机器码（十六进制字符串）
    if all(c in "0123456789abcdefABCDEF " for c in code):
        return "machine_code"
    else:
        return "assembly"
    # 不是机器码就是汇编码


LOG.debug("类型分析模块正常导入")

if __name__ == '__main__':
    # 测试代码类型判断功能
    print(is_assembly_or_machine_code("mov eax, 1"))  # 应该输出 assembly
    print(is_assembly_or_machine_code("B8 01 00 00 00"))  # 应该输出 machine_code
    example_memory = bytearray([
        0xB8, 0x01, 0x00, 0x00, 0x00,   # mov eax, 1
        0xC3,                           # ret
        0x55,                           # push ebp
        0x89, 0xE5                      # mov ebp, esp
    ])
    print(is_assembly_or_machine_code(example_memory))  # 应该输出 machine_code
