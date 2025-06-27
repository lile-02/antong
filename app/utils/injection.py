import ctypes
from ctypes import wintypes
import pymem

from app.utils.log import LOG

import app.utils.type_analysis as type_analysis
import app.utils.memory as memory

# 定义Windows常量
PAGE_EXECUTE_READWRITE = 0x40

LOG.debug("导入代码注入模块")


def __log_decorator(func):
    # 模块内的日志装饰器
    LOG.logger.name = "utils.injection."

    def wrapper(*args, **kwargs):
        LOG.debug(f"调用 {func.__name__} 函数")
        return func(*args, **kwargs)
    return wrapper


@__log_decorator
def injection_code(process_id, address, machine_code):
    """
    注入代码(完全基于kernel32 API实现)

    Args:
        process_id (int): 进程ID
        address (int/str): 注入地址(支持16进制字符串)
        machine_code (bytes): 机器码字节

    Returns:
        tuple: (起始地址, 结束地址)
    """
    # 兼容 machine_code 为 bytes 类型
    if isinstance(machine_code, str):
        try:
            # 区分是不是机器码序列
            if type_analysis.is_assembly_or_machine_code(machine_code) == "machine_code":
                machine_code = bytes.fromhex(machine_code)
            else:
                machine_code = bytes(machine_code)
        except Exception as e:
            raise TypeError("machine_code 类型错误")
    elif isinstance(machine_code, bytearray):
        try:
            machine_code = bytes(machine_code)
        except Exception as e:
            raise TypeError("machine_code 类型错误")

    # 地址处理
    if isinstance(address, str):
        address = int(address, 16) if address.startswith(
            '0x') else int(address)

    # 统一转换为指针类型(兼容32/64位)
    address_ptr = ctypes.c_void_p(address)
    original_address = address  # 保存原始值用于返回

    # 获取进程句柄
    PROCESS_ALL_ACCESS = 0x1F0FFF
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    process_handle = kernel32.OpenProcess(
        PROCESS_ALL_ACCESS, False, process_id)
    if not process_handle:
        raise MemoryError(f"无法打开进程: {ctypes.get_last_error()}")

    try:
        # 设置内存保护
        old_protect = wintypes.DWORD()
        if not kernel32.VirtualProtectEx(
            process_handle,
            address_ptr,
            len(machine_code),
            PAGE_EXECUTE_READWRITE,
            ctypes.byref(old_protect)
        ):
            raise MemoryError(f"设置内存保护失败: {ctypes.get_last_error()}")

        # 写入机器码
        # written = ctypes.c_size_t()
        if not kernel32.WriteProcessMemory(
            process_handle,
            address_ptr,
            ctypes.create_string_buffer(machine_code),
            len(machine_code),
            ctypes.byref(ctypes.c_size_t())
        ):
            raise MemoryError(f"写入内存失败: {ctypes.get_last_error()}")

        return original_address, original_address + len(machine_code) - 1

    finally:
        kernel32.CloseHandle(process_handle)


LOG.debug("正常导入代码注入模块")
