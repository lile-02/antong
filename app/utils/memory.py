
import pymem
import ctypes

from ctypes import wintypes

from app.utils.log import LOG, log_decorator
import app.utils.compilation as compilation
import app.utils.type_analysis as type_analysis

LOG.debug("导入内存操作模块")

# Windows API常量
PROCESS_ALL_ACCESS = (0x000F0000 | 0x00100000 | 0xFFF)
MEM_COMMIT = 0x00001000
MEM_RESERVE = 0x00002000
MEM_TOP_DOWN = 0x00100000
PAGE_READWRITE = 0x04
MEM_RELEASE = 0x8000

kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

# 定义Windows API函数原型
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.OpenProcess.argtypes = (
    wintypes.DWORD,  # dwDesiredAccess
    wintypes.BOOL,   # bInheritHandle
    wintypes.DWORD   # dwProcessId
)

kernel32.VirtualAllocEx.restype = wintypes.LPVOID
kernel32.VirtualAllocEx.argtypes = (
    wintypes.HANDLE,  # hProcess
    wintypes.LPVOID,  # lpAddress
    wintypes.ULONG,   # dwSize
    wintypes.ULONG,   # flAllocationType
    wintypes.ULONG    # flProtect
)

kernel32.VirtualFreeEx.restype = wintypes.BOOL
kernel32.VirtualFreeEx.argtypes = (
    wintypes.HANDLE,  # hProcess
    wintypes.LPVOID,  # lpAddress
    wintypes.ULONG,   # dwSize
    wintypes.ULONG    # dwFreeType
)

kernel32.WriteProcessMemory.restype = wintypes.BOOL
kernel32.WriteProcessMemory.argtypes = (
    wintypes.HANDLE,  # hProcess
    wintypes.LPVOID,  # lpBaseAddress
    wintypes.LPVOID,  # lpBuffer
    wintypes.ULONG,   # nSize
    ctypes.POINTER(wintypes.ULONG)  # lpNumberOfBytesWritten
)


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
def get_mem_address(process_id, offset):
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

    address = base_address + offset[0]
    LOG.debug(f"基地址指向: {address}({hex(address)})")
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
    # 处理传入参数
    start = type_analysis.hex_check(start)
    end = type_analysis.hex_check(end)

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
def get_memory_bytes(process_id, address, length=1):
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
    address = type_analysis.hex_check(address)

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
        tuple[int, int, bytearray]: (代码块起始地址, 代码块结束地址, 代码块的机器码序列)
    '''
    # 参数验证
    address = type_analysis.hex_check(address)

    machine_code_array = bytearray()  # 读取到的机器码序列
    tmp_machine_code = bytearray()  # 临时存储机器码序列

    flag_final = False  # 为防止指令没有读全，需要在找到代码块结束位置之后再读取一次
    jmp_list = []  # 二维列表，记录每个跳转指令的跳转起始点和终点

    read_len = 60  # 读取内存字节,一条指令最长是15字节，所以一次读取15个字节能保证至少读取到一条指令。
    # 因为每读取一次要遍历一次，为了性能考虑，一次读取60个字节
    while max_bytes > 0:

        cursor = address  # 模拟的指针，用于标记执行到哪一条代码

        try:
            tmp_machine_code = get_memory_bytes(
                process_id, cursor, read_len)
            max_bytes -= read_len
        except MemoryError as e:
            LOG.error(f"获取内存字节失败: {str(e)}")
            raise MemoryError(f"获取内存字节失败: {str(e)}")

        machine_code_array.extend(tmp_machine_code)

        # 编译指令
        compilation_code = compilation.disassemble_code(
            address, machine_code_array)

        # FIXME 每次遍历都要从头开始，既然在最后一次记录了cursor，可以直接从cursor开始遍历。
        for i in compilation_code:
            if "ret" in i:  # 遇到ret指令，代码块结束
                cursor = i
                flag_final = True
                break
            elif "j" == compilation_code[i][0:1]:
                # 遇到跳转类指令，判断他跳转的距离，以便区分是否是流程控制。
                if "jmp" not in compilation_code[i]:
                    # 非jmp指令，说明是条件跳转，直接无视这条指令。

                    break

        if flag_final:
            break
        else:
            cursor = cursor + read_len  # 指针指向下一条指令

    # 计算代码块长度
    len = cursor - address
    machine_code_array = machine_code_array[:len]

    return (address, cursor, machine_code_array)


@log_decorator("utils.memory")
def allocate_memory(process_id: int, length: int):
    '''
    申请一块内存空间

    Args:
        process_id (int): 目标进程ID
        length (int): 要申请的内存空间长度，单位字节

    returns:
        tuple[int, int]: (起始地址, 结束地址)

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

    # except pymem.exception.ProcessError:
    #     error_msg = f"无法找到进程ID: {process_id}"
    #     LOG.error(error_msg)
    #     raise MemoryError(error_msg)
    # except pymem.exception.MemoryAllocationError as e:
    #     error_msg = f"内存分配失败: {str(e)}"
    #     LOG.error(error_msg)
    #     raise MemoryError(error_msg)
    except Exception as e:
        error_msg = f"内存分配发生意外错误: {str(e)}"
        LOG.error(error_msg)
        raise MemoryError(error_msg)


@log_decorator("utils.memory")
def allocate_memory_near(process_id, target_address, size, protection=PAGE_READWRITE):
    """
    在指定进程的指定地址申请一块内存。
    如果没申请到，返回None

    Args:
        process_id: 目标进程id
        target_address: 要分配的目标地址
        size: 要分配的内存大小(字节)
        protection: 内存保护标志，默认可读写

    Returns:
        Optional[tuple[int, int]]: (起始地址, 结束地址) | None
    """
    # 验证参数
    target_address = type_analysis.hex_check(target_address)

    h_process = kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, process_id)
    if not h_process:
        return None

    LOG.debug(f"尝试在{target_address}分配内存")
    address = kernel32.VirtualAllocEx(
        h_process,
        target_address,
        size,
        MEM_RESERVE | MEM_COMMIT,
        protection
    )

    if not address:
        kernel32.CloseHandle(h_process)
        return None

    return (address, address + size)


@log_decorator("utils.memory")
def get_near_empty_code_sequence(process_id, address, sequence_len, max_bytes=2147483647):
    """
    在内存中搜索最近（包括前后）的连续空代码序列，未搜索到返回None

    Args:
        process_id (int): 目标进程ID
        address (str): 0x开头的16进制字符串，起始搜索地址
        sequence_len (int): 空代码序列长度
        max_bytes (int): 最大前后搜索字节数，默认2GB（近跳转最远距离为±2GB）

    Returns:
        Optional[tuple[int, int]]: (起始地址, 结束地址) | None
    """

    # class CacheBlocks():
    #     def __init__(self):
    #         '''
    #         self.data 数据块
    #         self.cursor 内部指针（相对起始地址的偏移）
    #         self.start 起始地址
    #         self.end 结束地址,是最后一个字节的下一个地址
    #         '''
    #         self.data = None
    #         self.cursor = 0x0
    #         self.start = 0x0
    #         self.end = 0x0

    #     @log_decorator("utils.memory.CacheBlocks")
    #     def debug_print(self):
    #         LOG.debug(
    #             f"缓存块: 起始地址={hex(self.start)}, 结束地址={hex(self.end)}, 内部指针={hex(self.cursor)}")
    #         LOG.debug(f"缓存块内容: {self.data} hex={self.data.hex(' ')}")

    @log_decorator("utils.memory.get_near_empty_code_sequence")
    def __find_empty_sequence(mode, empty, cursor):
        '''
        搜索连续空代码序列

        Args:
            mode (bool): True: 前方搜索，False: 后方搜索
            empty (list): # 这些字节被认为是“空”字节
            cursor (int): 起始指针

        Returns:
            Optional[tuple[int, int]]: (起始地址, 离起始地址的距离) | None
        '''
        if mode == True:
            mode = "front"
        else:
            mode = "back"

        LOG.debug(f"({mode})搜索空代码序列，起始指针={hex(cursor)}，长度{sequence_len}字节")

        count = 0
        step = 0
        while True:
            if mode == "front":
                cursor += 1
            else:
                cursor -= 1

            step += 1

            if step > max_bytes:
                LOG.debug(f"({mode})搜索到最大字节数，未找到空代码序列")
                return None

            if int(pm.read_bytes(cursor, 1)[0]) in empty:
                count += 1
                # LOG.debug(f"计数器: {count}")
            else:
                count = 0

            if count == sequence_len:
                LOG.debug(f"({mode})最近的空代码序列结束地址: {hex(cursor)}")
                return (cursor, step)
    # 参数处理
    sequence_len += 2  # 前后留一个字节做“防火墙”
    address = type_analysis.hex_check(address)
    max_bytes = max_bytes - sequence_len  # 防止超出jmp范围

    empty = [0x90, 0xCC]  # 这些字节被认为是“空”字节
    # 0x00 因为可能会被程序当作数据使用，所以不考虑

    pm = pymem.Pymem(process_id)  # 内存对象

    # 先往前搜索

    # cursor = address  # 起始指针
    front = __find_empty_sequence(True, empty, address)
    back = __find_empty_sequence(False, empty, address)

    if front is None and back is None:
        return None
    elif front is None:
        return back
    elif back is None:
        return front
    else:
        if front[1] < back[1]:
            # 减1和加2是因为前后各一个字节作为“防火墙”。
            # 并且函数的返回值是结尾的坐标，所以要减1。
            return (front[0]-sequence_len+2, front[0]-1)
        else:
            # 往前搜索要反着算
            return (back[0]+1, back[0]+sequence_len-2)

    # # 第一次构建缓存块对象
    # block_prev = CacheBlocks()
    # block_next = CacheBlocks()
    # block = CacheBlocks()

    # block_prev.start = cursor
    # block_prev.end = block_prev.start + sequence_len
    # block_prev.data = get_memory_bytes(process_id, cursor, sequence_len)

    # block_prev.debug_print()

    # block_next.start = block_prev.end
    # block_next.end = block_next.start + sequence_len
    # block_next.data = get_memory_bytes(
    #     process_id, block_next.start, sequence_len)

    # block_next.debug_print()

    # block.start = block_prev.start
    # block.end = block_next.end
    # block.data = block_prev.data + block_next.data

    # block.debug_print()

    # # 在缓存块中搜索空代码序列
    # for i in block.data:
    #     if i in empty:
    #         print(i)

    # # 第二次构建
    # while max_bytes > 0:


@log_decorator("utils.memory")
def get_process_memory_range(process_name):
    """
    获取进程的内存使用范围

    Args:
        process_name: 进程名称(如"EnderLiliesSteam-Win64-Shipping.exe")

    Returns:
        list[dict]: 包含内存范围信息的字典列表
    """
    try:
        pid = get_process_id(process_name)
        if not pid:
            print(f"未找到进程: {process_name}")
            return None

        pm = pymem.Pymem()
        pm.open_process_from_id(pid)

        memory_info = []

        # 获取进程基地址信息
        base_address = pm.process_base.lpBaseOfDll
        memory_info.append({
            'BaseAddress': hex(base_address),
            'EndAddress': hex(base_address + pm.process_base.SizeOfImage),
            'RegionSize': f"{pm.process_base.SizeOfImage:,} bytes",
            'Type': 'Main Module'
        })

        # 使用最兼容的方法获取内存信息
        try:
            # 获取模块列表
            modules = list(
                pymem.process.enum_process_module(pm.process_handle))
            for module in modules:
                memory_info.append({
                    'BaseAddress': hex(module.lpBaseOfDll),
                    'EndAddress': hex(module.lpBaseOfDll + module.SizeOfImage),
                    'RegionSize': f"{module.SizeOfImage:,} bytes",
                    'Type': 'Module'
                })
        except Exception as e:
            print(f"获取模块信息时出错: {e}")

        return memory_info

    except Exception as e:
        print(f"获取内存范围失败: {e}")
        return None


LOG.debug("内存操作模块正常导入")
