
import pymem
try:
    from app.utils.log import LOG
    import app.utils.compilation as compilation
except ModuleNotFoundError:
    from log import LOG
    import compilation

LOG.debug("导入内存操作模块")


def get_process_id(process_name):
    """
    获取进程id

    Args:
        process_name(str): 进程名

    Returns:
        int: 进程id
    """
    try:
        # 使用pymem.process模块枚举进程
        process = pymem.process.process_from_name(process_name)
        if not process:
            raise pymem.exception.ProcessError(f"找不到进程: {process_name}")

        # 安全获取进程ID属性
        process_id = getattr(process, 'th32ProcessID', None) or \
            getattr(process, 'process_id', None)
        if process_id is None:
            raise AttributeError("进程对象缺少ID属性")

        LOG.debug(f"找到进程: {process_name}, PID: {process_id}")
        return process_id

    except pymem.exception.ProcessError as e:
        LOG.error(f"进程操作错误: {str(e)}")
        raise
    except AttributeError as e:
        LOG.error(f"进程对象属性错误: {str(e)}")
        raise
    except Exception as e:
        LOG.error(f"获取进程ID时发生错误: {str(e)}")
        raise


def get_mem_address(process_id, offset):  # TODO 目前只支持32位，需要支持64位
    """
    获取内存地址

    Args:
        process_id(int): 进程id
        offset(list[int]): 偏移量

    Returns:
        int: 内存地址

    """

    # 获取进程内存基址
    pm = pymem.Pymem(process_id)
    LOG.debug(f"进程名: {pm.process_base.name},id: {process_id}")
    base_address = pm.process_base.lpBaseOfDll
    LOG.debug(f"base_address: {base_address}（{hex(base_address)}）")

    address = pm.read_int(base_address + offset[0])
    LOG.debug(f"基地址指向（值）: {address}({hex(address)})")
    # 计算偏移地址
    # 偏移地址
    for i in range(1, len(offset)-1):
        # 指针取值
        try:
            LOG.debug(f"{address}偏移{offset[i]}至{base_address + offset[i]}")
            address = pm.read_int(address + offset[i])
            LOG.debug(f"指针取值: {address}")
        except Exception as e:
            LOG.error(
                f"获取{address}偏移{offset[i]}至{base_address + offset[i]}指针取值失败")
            LOG.error(str(e))
            raise Exception("指针取值失败")

    address = address + offset[-1]
    LOG.debug(f"最终地址: {address}，值为: {pm.read_int(address)}")
    return address


def get_memory_bytes(process_id, address, length=1):
    """
    读取指定内存地址的原始字节

    Args:
        process_id (int): 目标进程ID
        address (int): 要读取的内存地址
        length (int): 要读取的字节长度，默认为1

    Returns:
        bytearray: 读取到的原始字节数组(可变)

    """
    # 参数验证
    if not isinstance(address, int):
        try:
            address = int(address, 16)
        except ValueError:
            raise TypeError("地址必须是整数或十六进制字符串")
    if not isinstance(length, int) or length <= 0:
        raise ValueError("长度必须是正整数")
    if process_id is None:
        raise ValueError("必须提供有效的进程ID")

    try:
        LOG.debug(f"尝试读取内存: PID={process_id}, 地址={hex(address)}, 长度={length}")
        pm = pymem.Pymem(process_id)
        bytes_data = pm.read_bytes(address, length)

        # 记录读取到的字节内容
        LOG.debug(f"内存读取成功: 地址={hex(address)}, 内容={bytes_data.hex(' ')}")
        return bytearray(bytes_data)

    except pymem.exception.ProcessError:
        error_msg = f"无法找到进程ID: {process_id}"
        LOG.error(error_msg)
        raise MemoryError(error_msg)
    except pymem.exception.MemoryReadError as e:
        error_msg = f"无法读取内存地址 {hex(address)}: {str(e)}"
        LOG.error(error_msg)
        raise MemoryError(error_msg)
    except Exception as e:
        error_msg = f"内存读取发生意外错误: {str(e)}"
        LOG.error(error_msg)
        raise MemoryError(error_msg)


def get_code_block(process_id, address):
    '''
    获取内存地址中的一个代码块：
    1.从一个有效的指令序列起始点（指非填充/调试断点指令，如非nop/int3等），到一个明确的控制流转移指令（如jmp/ret/call/jcc等）为止，可以认为是一个基本代码块
    2.如果在代码块内部遇到条件跳转指令（如jmp/jcc等），若这些跳转在逻辑上构成代码的分流（类似if-else），则在这个分流逻辑里面的控制流转移指令，不会被认为是代码块的终止。

    Args:
        process_id (int): 目标进程ID
        address (int): 要读取的内存地址

    Returns:


    '''

    pass


def allocate_memory(process_id, length):
    '''
    申请一块内存空间

    Args:
        process_id (int): 目标进程ID
        length (int): 要申请的内存空间长度，单位字节

    returns:
        int: 申请到的内存地址（起始位）
        int: 申请到的内存地址（结束位）

    '''
    # 参数验证
    if not isinstance(process_id, int) or process_id <= 0:
        raise ValueError("必须提供有效的进程ID")
    if not isinstance(length, int) or length <= 0:
        raise ValueError("长度必须是正整数")

    try:
        LOG.debug(f"尝试分配内存: PID={process_id}, 长度={length}字节")
        pm = pymem.Pymem(process_id)

        # 分配内存
        address = pm.allocate(length)
        LOG.debug(
            f"内存分配成功: 起始地址= {hex(address)} , 结束地址= {hex(address + length)} ")

        return hex(address), hex(address + length)

    except pymem.exception.ProcessError:
        error_msg = f"无法找到进程ID: {process_id}"
        LOG.error(error_msg)
        raise MemoryError(error_msg)
    except pymem.exception.MemoryAllocationError as e:
        error_msg = f"内存分配失败: {str(e)}"
        LOG.error(error_msg)
        raise MemoryError(error_msg)
    except Exception as e:
        error_msg = f"内存分配发生意外错误: {str(e)}"
        LOG.error(error_msg)
        raise MemoryError(error_msg)


if __name__ == "__main__":
    try:
        process_id = get_process_id("PlantsVsZombies.exe")
        address = get_mem_address(process_id, [0x6BC410, 0, 0x768, 0x5560])
    except Exception as e:
        print(f"错误: {str(e)}")

    address = 0x008AF815
    machine_code = get_memory_bytes(
        process_id, address, 15)  # 32位x86架构，一条指令最长15字节
    machine_code_len = len(machine_code)
    print(f"机器码长度: {machine_code_len}")
    killkiss = compilation.disassemble_code(address, machine_code)

    # 008AF800

LOG.debug("内存操作模块正常导入")
