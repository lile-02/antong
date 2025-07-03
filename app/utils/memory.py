
import pymem

from app.utils.log import LOG
import app.utils.compilation as compilation

LOG.debug("导入内存操作模块")

@log_decorator("utils.memory")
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


@log_decorator("utils.memory")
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


@log_decorator("utils.memory")
def __parse_pattern(aob_code):
    """解析特征码字符串为模式列表（支持通配符?和??）"""
    pattern = []
    for part in aob_code.split():
        if part == '?' or part == '??':
            pattern.append(None)
        else:
            pattern.append(int(part, 16))
    return pattern


@log_decorator("utils.memory")
def __find_longest_continuous_subpattern(pattern):
    """查找模式中最长的连续确定字节序列"""
    max_length = 0
    max_start = 0
    current_length = 0
    current_start = -1

    for i, byte in enumerate(pattern):
        if byte is not None:
            if current_length == 0:
                current_start = i
                current_length = 1
            else:
                current_length += 1
        else:
            if current_length > max_length:
                max_length = current_length
                max_start = current_start
            current_length = 0

    # 检查最后一段
    if current_length > max_length:
        max_length = current_length
        max_start = current_start

    return pattern[max_start:max_start+max_length], max_start


@log_decorator("utils.memory")
def __aob_scan(pm, start, end, aob_code):
    """
    高效搜索特征码
    :param pm: pymem.Pymem实例
    :param start: 搜索起始地址
    :param end: 搜索结束地址
    :param aob_code: 特征码字符串（如"41 89 48 34 49 8B C8"）
    :return: 匹配地址或None
    """
    # 解析特征码
    pattern = __parse_pattern(aob_code)
    pattern_len = len(pattern)
    if pattern_len == 0:
        return None

    # 查找最长连续确定字节序列
    sub_pattern, sub_start_idx = __find_longest_continuous_subpattern(pattern)
    sub_len = len(sub_pattern) if sub_pattern else 0

    # 处理全通配符情况
    if sub_len == 0:
        if start <= end - pattern_len:
            return start
        return None

    # 计算块大小和重叠区域
    overlap = pattern_len - 1
    block_size = max(1024 * 1024, pattern_len * 2)  # 最小块大小为模式长度的两倍

    current_addr = start
    while current_addr < end:
        # 计算当前块结束地址
        chunk_end = min(current_addr + block_size, end)
        chunk_size = chunk_end - current_addr

        # 跳过过小的块
        if chunk_size < pattern_len:
            current_addr = chunk_end
            continue

        try:
            # 读取内存块
            chunk = pm.read_bytes(current_addr, chunk_size)
        except Exception:
            current_addr = chunk_end
            continue

        # 在块中搜索子模式
        sub_bytes = bytes(sub_pattern)
        offset = 0
        while offset < len(chunk) - sub_len + 1:
            # 使用快速搜索算法定位子模式
            pos = chunk.find(sub_bytes, offset)
            if pos == -1:
                break

            # 计算完整模式起始地址
            match_addr = current_addr + pos - sub_start_idx

            # 验证地址有效性
            if match_addr < start or match_addr + pattern_len > end:
                offset = pos + 1
                continue

            # 验证地址是否在当前块有效范围内
            if match_addr < current_addr:
                offset = pos + 1
                continue

            # 读取完整模式数据
            try:
                start_in_chunk = match_addr - current_addr
                data = chunk[start_in_chunk:start_in_chunk + pattern_len]
            except IndexError:
                offset = pos + 1
                continue

            # 验证完整模式
            valid = True
            for i in range(pattern_len):
                if pattern[i] is not None and data[i] != pattern[i]:
                    valid = False
                    break

            if valid:
                return match_addr

            offset = pos + 1

        # 移动到下一个块（考虑重叠）
        current_addr += block_size - overlap

    return None


@log_decorator("utils.memory")
def get_address_by_aob(process_id, aob):
    # 使用 aob 搜索
    # 获得进程的基地址
    pm = pymem.Pymem(process_id)
    base_address = pm.process_base.lpBaseOfDll
    LOG.debug(f"process base_address: {base_address}（{hex(base_address)}）")
    LOG.debug(f"搜索特征码: {aob}")
    end_address = 0x7FFFFFFFFFFF  # 最大地址

    address = __aob_scan(pm, base_address, end_address, aob)
    address = hex(address)
    return address


@log_decorator("utils.memory")
def get_memory_bytes(process_id, address="", length=1):
    """
    读取指定内存地址的原始字节

    Args:
        process_id (int): 目标进程ID
        address (int): 要读取的内存地址
        length (int): 要读取的字节长度，默认为1
        aob (str): 如果 aob 不为 None ，则使用 aob 搜索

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


@log_decorator("utils.memory")
def get_code_block(process_id, address, max_bytes=3000, aob_code: str = None):
    '''
    获取内存地址中的一个代码块：
    1.从一个有效的指令序列起始点（指非填充/调试断点指令，如非nop/int3等），到一个明确的控制流转移指令（如jmp/ret/jcc等）为止，可以认为是一个基本代码块
    2.如果在代码块内部遇到条件跳转指令（如jmp/jcc等），若这些跳转在逻辑上构成代码的分流（类似if-else），则在这个分流逻辑里面的控制流转移指令，不会被认为是代码块的终止。
    3.因为 call 还会回来，所以不算是代码块的终止。

    Args:
        process_id (int): 目标进程ID
        address (int): 代码块的起始16进制地址
        max_bytes (int): 最大代码块长度，默认3000 bytes（左右）

        aob_code (str): 如果 aob_code 不为 None ，则使用 aob_code 搜索

    Returns:
        int: 代码块起始地址
        int: 代码块结束地址
        bytearray: 代码块的机器码序列
    '''
@log_decorator("utils.memory")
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


LOG.debug("内存操作模块正常导入")
