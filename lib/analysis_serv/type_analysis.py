
from lib.base_serv.log import LOG, log_decorator

LOG.debug("类型分析模块导入")


@log_decorator("utils.type_analysis")
def is_assembly_or_machine_code(code):
    '''
    判断输入代码是汇编代码还是机器码

    Args:
        code(optinal[str,bytes,bytearray]): 要判断的代码

    Returns:
        str: "assembly" - 汇编代码
             "machine_code" - 机器码
             "unknown" - 无法确定类型
    '''
    if isinstance(code, (bytes, bytearray, int)):
        return "machine_code"

    if not isinstance(code, str):
        return "unknown"

    # 检查是否是机器码（十六进制字符串）
    if all(c in "0123456789abcdefABCDEF " for c in code):
        return "machine_code"
    else:
        return "assembly"
    # 不是机器码就是汇编码


def bytearray_check(bytearray_obj):
    '''
    统一输入的字节数组格式为python的字节数组类型。
    输入如："8B 81 FC 00 00 00 C3"、"90909090"、b"8B81FC000000C3"、bytearray(b"8B81FC000000C3")等等。

    Args:
        bytearray_obj(optional[str,bytes,bytearray]): 要转换的字节数组
    Returns:
        bytearray: 转换后的字节数组
    '''

    if isinstance(bytearray_obj, (bytes, bytearray)):
        # 判断是否是字节数组类型
        return bytearray(bytearray_obj)
    elif isinstance(bytearray_obj, str):
        # 判断是否是字符串类型
        if all(c in "0123456789abcdefABCDEF " for c in bytearray_obj):
            # 判断字符串是否是16进制字符串
            # 去除空格
            bytearray_obj = bytearray_obj.replace(" ", "")
            # 判断是否为偶数长度
            if len(bytearray_obj) % 2 == 1:
                # 奇数长度，抛出异常
                raise ValueError(
                    f"bytearray_check 输入参数 {bytearray_obj} 长度为奇数，不是16进制字符串")
            return bytearray.fromhex(bytearray_obj)
        else:
            # 字符串不是16进制字符串，抛出异常
            raise TypeError(
                f"bytearray_check 输入参数 {bytearray_obj} 类型错误：{type(bytearray_obj)}")
    else:
        # 输入参数类型错误，抛出异常
        raise TypeError(
            f"bytearray_check 输入参数 {bytearray_obj} 类型错误：{type(bytearray_obj)}")


@log_decorator("utils.type_analysis")
def hex_check(hex_str):
    '''
    统一内存地址格式为python的16进制类型。
    常规用法为
    address = hex_check(address_str)

    Args:
        hex_str(optional[str,int]): 内存地址字符串，字符串用0x开头
    Returns:
        optional[int]: 整数
    '''
    # 0x、0o、0b 是源代码中的字面量表示法，Python 在运行时将它们统一解析为 int 类型的值，逻辑上等价于对应的十进制数，但内存中以二进制形式存储（对用户透明）。

    if isinstance(hex_str, str):
        hex_str = hex_str.strip()
        if hex_str.startswith("0x") or hex_str.startswith("0X"):
            hex_str = hex_str[2:]
        if all(c in "0123456789abcdefABCDEF" for c in hex_str):
            return int(hex_str, 16)
        else:
            raise TypeError(f"hex_check {hex_str}并非以0x开头的16进制字符串")
    elif isinstance(hex_str, int):
        return hex_str
    else:
        raise TypeError(f"hex_check 输入参数 {hex_str} 类型错误：{type(hex_str)}")


@log_decorator("utils.type_analysis")
def oct_check(oct_str):
    '''
    统一内存地址格式为python的8进制类型

    Args:
        oct_str(optional[str,int]): 内存地址字符串，字符串用0o开头
    Returns:
        int: 整数，如果输入参数类型错误则抛出异常
    '''

    if isinstance(oct_str, str):
        oct_str = oct_str.strip()
        if oct_str.startswith("0o") or oct_str.startswith("0O"):
            oct_str = oct_str[2:]
        if all(c in "01234567" for c in oct_str):
            return int(oct_str, 8)
        else:
            raise TypeError(f"oct_check {oct_str}并非以0o开头的8进制字符串")
    elif isinstance(oct_str, int):
        return oct_str
    else:
        raise TypeError(f"oct_check 输入参数 {oct_str} 类型错误：{type(oct_str)}")


LOG.debug("类型分析模块正常导入")
