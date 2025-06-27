
from app.utils.log import LOG

LOG.debug("类型分析模块导入")


def __log_decorator(func):
    # 模块内的日志装饰器
    LOG.logger.name = "utils.type_analysis."

    def wrapper(*args, **kwargs):
        LOG.debug(f"调用 {func.__name__} 函数")
        return func(*args, **kwargs)
    return wrapper


@__log_decorator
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
