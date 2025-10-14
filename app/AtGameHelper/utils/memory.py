
import pymem
import ctypes

from typing_extensions import deprecated
from ctypes import wintypes
from typing import Union

from lib.base_serv.log import LOG, log_decorator
import app.AtGameHelper.utils.compilation as compilation
import lib.analysis_serv.type_analysis as type_analysis

from app.Core.core.config import AOB_WILDCARD

LOG.debug("game_helper 导入内存操作模块")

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
def get_process_id(process_name):
    """
    获取进程id

    BUG 如果有多个同名进程怎么处理？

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
def get_module_base_address(process_id, module_name, pm: pymem.Pymem = None):
    """
    获取模块基址

    Args:
        process_id(int): 进程id
        module_name(str): 模块名

    Returns:
        int: 模块基址
    """
    try:
        if pm is None:
            pm = pymem.Pymem(process_id)

        # 枚举模块
        for module in pm.list_modules():
            if module.name.lower() == module_name.lower():
                # 记录模块基址
                base_address = module.lpBaseOfDll
                LOG.debug(f"找到模块: {module_name}, 基址: {hex(base_address)}")
                return base_address

        # 未找到模块
        LOG.error(f"未找到模块: {module_name}")
        return None

    except Exception as e:
        LOG.error(f"获取模块基址时发生错误: {str(e)}")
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


@log_decorator(__name__)
def get_memory_value(process_id: int, address: Union[str, int], type: str, length: int = 1, encoding: str = "utf-8", ctype: str = None, pm: pymem.Pymem = None) -> any:
    """
    读取内存数据

    Args:
        process_id (int): 目标进程ID
        address (Union[str, int]): 内存起始地址
        type(str): 要读取的数据类型("int"/"float"/"double"/"str"/"bytes")
        length (int): type = Union[bytes, string] 时 读取的字节长度，默认为1
        encoding (str): type = string 时 字符串编码，默认为utf-8
        ctype (str): type = ctype 时 自定义类型，如果不为None，则使用ctypes读取数据
        pm (pymem.Pymem): 已打开的Pymem对象，如果为None，则自动打开

    Returns:
        any: 读取到的值
    """
    address = type_analysis.hex_check(address)

    try:
        if pm is None:
            pm = pymem.Pymem(process_id)
        match type:
            case "bool":
                value = pm.read_bool(address)
            case "bytes":
                value = pm.read_bytes(address, length)
            case "char":
                value = pm.read_char(address)
            case "ctype":
                value = pm.read_ctype(address, ctype)
            case "double":
                value = pm.read_double(address)
            case "float":
                value = pm.read_float(address)
            case "int":
                value = pm.read_int(address)
            case "long":
                value = pm.read_long(address)
            case "longlong":
                value = pm.read_longlong(address)
            case "short":
                value = pm.read_short(address)
            case "string":
                value = pm.read_string(address, length, encoding)
            case "uchar":
                value = pm.read_uchar(address)
            case "uint":
                value = pm.read_uint(address)
            case "ulonglong":
                value = pm.read_ulonglong(address)
            case "ushort":
                value = pm.read_ushort(address)
            case _:
                raise ValueError(f"不支持的类型 {type}")
    except Exception as e:
        error_msg = f"读取内存数据失败: {str(e)}"
        LOG.error(error_msg)
        raise MemoryError(error_msg)

    return value


@deprecated("get_memory_bytes 已弃用，请使用 get_memory_value")
@log_decorator("utils.memory")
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
    LOG.warning("get_memory_bytes 已弃用，请使用 get_memory_value")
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


@log_decorator("utils.memory")
def get_process_memory_range(process_id):
    """
    获取进程的内存使用范围

    Args:
        process_id: 进程id

    Returns:
        list[dict]: 包含内存范围信息的字典列表，每个字典包含:
            - BaseAddress: 基地址(十六进制字符串)
            - EndAddress: 结束地址(十六进制字符串)
            - RegionSize: 区域大小(格式化字符串)
            - Type: 类型('Main Module'或'Module')
            - ModuleName: 模块名称
    """
    try:
        pm = pymem.Pymem()
        pm.open_process_from_id(process_id)

        memory_info = []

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
                    'ModuleName': getattr(module, 'szModule', getattr(module, 'name', 'Unknown'))
                })
        except Exception as e:
            print(f"获取模块信息时出错: {e}")

        return memory_info

    except Exception as e:
        print(f"获取内存范围失败: {e}")
        return None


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

    except Exception as e:
        error_msg = f"内存分配发生意外错误: {str(e)}"
        LOG.error(error_msg)
        raise MemoryError(error_msg)


@log_decorator("utils.memory")
def allocate_memory_near(process_id, target_address, size, protection=PAGE_READWRITE) -> None | tuple[int, int]:
    """
    在指定进程的指定地址申请一块内存。
    返回值是申请到的内存的起始地址和结束地址。
    但实际上，由于windows的页机制，实际申请到的是4096字节的倍数的内存。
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
        LOG.warning(f"分配内存失败: 打开进程失败: {process_id}")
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
        LOG.debug(f"在{target_address}分配内存失败")
        kernel32.CloseHandle(h_process)
        return None

    return (address, address + size)


@log_decorator(__name__)
def check_aob_code(process_id: int, address: Union[str, int], aob_code: str, pm: pymem.Pymem = None) -> bool:
    """AOB校验
    因为支持通配符 ??，aob_code只允许str类型
    输入的 aob_code 为"8B 81 FC ?? ?? ?? C3" 或 "8B81FC??????C3"

    Args:
        process_id (int): 目标进程ID
        address (Union[str, int]): 内存起始地址
        aob_code (str): 要校验的AOB代码
        pm (pymem.Pymem, optional): 已连接的Pymem对象. Defaults to None.

    Returns:
        bool: 是否校验成功
    """

    # 确保 aob_code 是16进制字符串
    if all(c in "?0123456789abcdefABCDEF " for c in aob_code):
        # 去除空格
        aob_code = aob_code.replace(" ", "")
        # 判断是否为偶数长度
        if len(aob_code) % 2 == 1:
            # 奇数长度，抛出异常
            raise ValueError(
                f"check_aob_code 输入参数 {aob_code} 长度为奇数，不是16进制字符串")
    else:
        raise ValueError(
            f"check_aob_code 输入参数 {aob_code} 含有非法字符(!=0-9,a-f,A-F,?)，不是16进制字符串")

    aob_code_len = len(aob_code) // 2  # 字节长度

    if pm is None:
        pm = pymem.Pymem(process_id)

    real_code = get_memory_value(
        process_id, address, "bytes", aob_code_len, pm=pm)
    real_code = type_analysis.bytearray_check(real_code)

    # 因为存在 ?? 通配符，所以需要逐字节比较
    for i in range(aob_code_len):
        real_byte = "{:02X}".format(real_code[i])
        aob_byte = aob_code[i*2:i*2+2].upper()
        if aob_byte in AOB_WILDCARD:
            continue
        if aob_byte != real_byte:
            LOG.debug(f"校验失败: 第{i+1}字节校验失败, 实际值{real_byte}, 预期值{aob_byte}")
            return False
    return True


@log_decorator(__name__)
def write_memory_value(process_id: int, address: Union[str, int], value: Union[int, float, bytes], pm: pymem.Pymem = None) -> bool:
    """
    修改内存数据

    Args:
        process_id (int): 目标进程ID
        address (Union[str, int]): 内存起始地址
        value: 要写入的值
        pm (pymem.Pymem, optional): 已连接的Pymem对象. Defaults to None.
    Returns:
        bool: 是否修改成功
    """
    # 参数验证
    address = type_analysis.hex_check(address)
    LOG.debug(
        f"尝试修改内存数据: PID={process_id}, 地址={hex(address)}, 值={value}, 类型={type(value)}")

    try:
        if pm is None:
            pm = pymem.Pymem(process_id)
        # 区分不同类型的数据
        if isinstance(value, int):
            pm.write_int(address, value)
        elif isinstance(value, float):
            pm.write_float(address, value)
        elif isinstance(value, (bytes, bytearray)):
            # 反转顺序
            value = bytes(reversed(value))
            pm.write_bytes(address, value, length=len(value))
        elif isinstance(value, str):
            if value.startswith("0x"):
                value = bytes.fromhex(value[2:])
                value = bytes(reversed(value))
                pm.write_bytes(address, value, length=len(value))
            else:
                pm.write_string(address, value)
        else:
            raise ValueError("不支持的类型")
        return True
    except Exception as e:
        error_msg = f"修改内存数据失败: {str(e)}"
        LOG.error(error_msg)
        return False


LOG.debug("game_helper 内存操作模块正常导入")
