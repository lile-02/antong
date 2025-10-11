import struct

# from app.AtGameHelper.utils import type_analysis
from lib.base_serv.log import LOG, log_decorator
from app.AtGameHelper.models.game_helper import *
from app.Core.core.exceptions import AobError, PtrError
from app.Core.core.config import AOB_WILDCARD

import app.AtGameHelper.utils.memory as memory
import app.AtGameHelper.utils.injection as injection
import app.AtGameHelper.utils.compilation as compilation

import pymem
import re

LOG.debug("game_helper 服务导入初始化")


@log_decorator(__name__)
def __item_lower(item: ModeInjection):
    for i in range(len(item.injection_code)):
        try:
            item.injection_code[i] = item.injection_code[i].lower()
        except:
            pass


@log_decorator(__name__)
def __get_or_set_process_memory_range(process_id: int, reg: dict) -> list:
    """获取或设置进程内存范围

    Args:
        process_id (int): 进程ID
        reg (dict): 注册表字典

    Returns:
        list: 进程内存范围列表
    """
    if reg.get("process_memory_range") is None:
        reg["process_memory_range"] = memory.get_process_memory_range(
            process_id)
    return reg["process_memory_range"]


@log_decorator(__name__)
def __get_restore_code(modifier: ModeInjection, reg: dict, process_id: int, pm: pymem.Pymem = None) -> None:
    """处理还原码
    还原码一定是校验码的连续子序列，因此校验码可以用来校验 还原码 的合法性。

    Args:

        modifier (ModeInjection): 修改项实例
        reg (dict): 注册表字典
        process_id (int): 进程ID
        pm (pymem.Pymem, optional): Pymem实例. Defaults to None.

    Returns:
        bytearray: 还原码

    """

    if reg.get("restore_code") is None:
        # 检定 还原码 中是否含有 ?? 符号，如果有，说明这个位置的还原码是可变的，需要走另外的逻辑
        flag = False
        for i in modifier.restore_code:
            if "??" in i:
                flag = True
                break
        # BUG 如果不是 ?? 的，需要检定对不对应的上。
        restore_code: bytearray
        if flag:

            restore_code_len: int
            tmp = ""
            for i in modifier.restore_code:
                tmp += i.replace(" ", "")

            if len(tmp) % 2 == 1:
                # 长度为奇数，说明在配置那里就写错了，报错
                raise AobError("restore_code解析失败：原始restore_code长度为奇数，请检查")
            restore_code_len = len(tmp) // 2

            if reg.get("injection_point") is None:
                raise AobError("reg的injection_point未找到")
            restore_code = memory.get_memory_value(
                process_id,
                reg["injection_point"],
                "bytes",
                restore_code_len,
                pm=pm)
            reg["restore_code"] = restore_code

        else:
            reg["restore_code"] = compilation.merge_machine_code(
                modifier.restore_code)

    restore_code = reg["restore_code"]
    return restore_code


@log_decorator(__name__)
def __check_ptr_dict_advanced(string: str, pointer_manager: PointerManager, process_id: int, pm: pymem.Pymem = None) -> str:
    """ # TODO 实际上注入点和跳回点也算两个特殊的指针，也可以计入pointer_manager
    使用 PointerManager 对象处理字符串中的指针表达式。

    Args:
        string (str): 待处理字符串。
        pointer_manager (PointerManager): 用于管理指针状态的实例。该对象会被就地修改。
        process_id (int): 进程ID。
        pm (pymem.Pymem): (可选) Pymem实例。

    Returns:
        str: 处理后的字符串。
    """
    if pm is None:
        pm = pymem.Pymem(process_id)

    # 如果 PointerManager 实例没有基地址，为其分配一个
    if pointer_manager.base_address is None:
        MEM_SIZE = 1024 * 1024  # 1MB
        new_base = pm.allocate(MEM_SIZE)
        pointer_manager.base_address = new_base
        LOG.info(f"为 PointerManager 分配了新的基地址: {hex(new_base)}")

    regular = r'ptr\[([^\]]+)\]'

    def replacer(match: re.Match) -> str:
        expression_str = match.group(1).strip()
        try:
            # 解析表达式
            parts = re.split(r'([+-])', expression_str)
            parts = [p.strip() for p in parts if p.strip()]

            base_name = ""
            expression_offset = 0

            if len(parts) == 1:
                base_name = parts[0]
            elif len(parts) == 3:
                part1, operator, part2 = parts
                if part1.lower().startswith('0x'):
                    offset_str, base_name = part1, part2
                else:
                    base_name, offset_str = part1, part2

                offset_val = int(offset_str, 16)
                expression_offset = offset_val if operator == '+' else -offset_val
            else:
                raise PtrError(f"指针表达式格式无法解析: '{expression_str}'")

            # 使用 PointerManager 来获取或分配地址
            ptr_runtime_address = pointer_manager.get_or_allocate_address(
                base_name)

            # 计算最终地址
            final_address = ptr_runtime_address + expression_offset
            return hex(final_address)

        except Exception as e:
            LOG.error(f"解析指针表达式 '{expression_str}' 时出错: {e}")
            raise PtrError(f"无效的指针表达式: '{expression_str}'") from e

    return re.sub(regular, replacer, string)


@log_decorator(__name__)
def code_injection(process_id: int, modifier: ModeInjection, respond: GamehelperRespond, bit_64: bool) -> GamehelperRespond:
    """# BUG 如果失败了不应该记录缓存

    注入/还原代码

    Args:
        process_id (int):
        modifier (ModeInjection): 修改项实例
        respond (GamehelperRespond): 响应实例
        bit_64 (bool): 是否64位汇编

    Raises:
        Exception: _description_

    Returns:
        GamehelperRespond: 响应实例
    """
    @log_decorator(".services.game_helper.code_injection")
    def __mode_injection():
        # 如果注册表里没有记录，则申请内存空间，并新增记录
        if reg.get("allocation_address") is None:
            # 确定存在这个模块并获取模块的结束地址
            for i in process_memory_range:
                if modifier.module == i["ModuleName"]:
                    target_address = int(i["EndAddress"], 16)  # 申请内存空间的目标地址
                    break
                else:  # 这行else 不能删，不然自动格式可能会把for else结构改成if else结构
                    continue
            else:
                LOG.error(f"【游戏修改器-服务层】[code:404]模块{modifier.module}未找到")
                respond.code = 404
                respond.msg = "[code:404]ModuleName未找到"
                return respond

            # 预留添加跳转回来的代码，以便正确预估注入代码的长度
            modifier.injection_code.append("jmp 00000000")
            injection_code_len = len(compilation.merge_machine_code(
                modifier.injection_code))

            # 申请内存空间，如果申请失败就往前步进重新申请
            memory_step = 1024 * 1024  # 步长为1MB
            count = 0  # 尝试次数
            max_count = 2047  # 最大尝试次数 超过这个就超出了jmp近跳转范围
            while reg.get("allocation_address") is None and count < max_count:
                count += 1
                target_address += memory_step  # 不断往前步进
                reg["allocation_address"] = memory.allocate_memory_near(
                    process_id,
                    target_address,
                    injection_code_len)
            if max_count == count:
                LOG.error(f"【游戏修改器-服务层】[code:000]内存申请达到最大步长，申请内存空间失败")
                respond.code = 000
                respond.msg = "[code:000]请重启游戏后再次尝试修改"
                return respond
            allocation_address = reg["allocation_address"]

            # 重写跳转指令
            modifier.injection_code[-1] = f"jmp {injection_point + 5}"

            for i in modifier.injection_code:
                LOG.debug(f"解析指针: {i}")
                __check_ptr_dict_advanced(i, ptr_manager, process_id, pm=pm)

            modifier.injection_code = compilation.merge_machine_code(
                modifier.injection_code,
                allocation_address[0]+injection_code_len - 5)
            injection.injection_code(
                process_id,
                allocation_address[0],
                modifier.injection_code)
        allocation_address = reg["allocation_address"]

        jump_code = [f"jmp {allocation_address[0]}"]
        jump_code = compilation.merge_machine_code(jump_code, injection_point)

        x = len(restore_code)-len(jump_code)  # 长度差值
        if x < 0:
            LOG.error(f"【游戏修改器-服务层】[code:000]restore_code长度不足")
            respond.code = 000
            respond.msg = "[code:000]修改项配置异常"
            return respond
        jump_code = jump_code + b"\x90"*(x)
        # 注入代码
        injection.injection_code(
            process_id,
            injection_point,
            jump_code)

        respond.code = 200
        respond.msg = "[code:200]success"
        reg["status"] = 1
        respond.state = reg["status"]
        return respond

    @log_decorator(".services.game_helper.code_injection")
    def __mode_restore(should_respond=True):
        '''
        Args:
            should_respond (bool): 是否返回响应。如果用于注入点修复相关的代码，则不需要返回响应。

        Returns:
            Optinal[mode_injection_respond]
        '''

        # 注入代码
        injection.injection_code(
            process_id,
            injection_point,
            restore_code)

        reg["status"] = 0
        if should_respond:
            respond.code = 200
            respond.msg = "[code:200]success"
            respond.state = reg["status"]
            return respond
        else:
            return None

    if bit_64:
        compilation.DEFAULT_MODE = "64"
    else:
        compilation.DEFAULT_MODE = "32"

    # 预处理
    # 全小写
    # __item_lower(modifier)

    # 取回注册信息
    reg = modifier.reg

    # 申请pymem实例
    try:
        pm = pymem.Pymem(process_id)
        LOG.debug(f"pymem实例（pid={process_id}）创建成功")
    except Exception as e:
        LOG.error(f"【游戏修改器-服务层】[code:000]pymem实例（pid={process_id}）创建失败：{e}")
        respond.code = 000
        respond.msg = "[code:000]游戏未启动，或修改器配置错误。"
        return respond

    # 获取进程的内存范围，计入注册表
    process_memory_range = __get_or_set_process_memory_range(process_id, reg)

    # 处理注入点，记录在注册id里
    # 如果不存在address的记录，则尝试寻找
    if reg.get("injection_point") is None:  # PERF 通过上面已经扫的地址计算偏移
        reg["injection_point"] = memory.get_module_base_address(
            process_id, modifier.module) + int(modifier.offset, 16)
    injection_point = reg["injection_point"]

    if reg.get("ptr_manager") is None:
        reg["ptr_manager"] = PointerManager()
    ptr_manager = reg["ptr_manager"]

    try:
        # 这里不在乎他取到的 restore_code 是什么，只要能用就行，反正之后有校验环节
        # ↑ BUG 逻辑还是有问题
        restore_code = __get_restore_code(modifier, reg, process_id, pm=pm)
    except AobError as e:
        LOG.debug(f"【游戏修改器-服务层】[code:000]aob_code相关错误：{e}")
        respond.code = 000
        respond.msg = "[code:000]修改项配置异常"
        return respond
    # 根据aob_code验证注入点是否正确
    # 需要验证aob_code的情况
    # - 现在是还原状态（第一次注入前也算还原状态）
    check_need_aob_code = reg.get(
        "status") is None or reg.get("status") == 0

    is_fixed = False

    if check_need_aob_code:
        if memory.check_aob_code(process_id, injection_point, modifier.aob_code, pm=pm):
            LOG.debug(f"aob_code验证成功")
        else:
            LOG.error(f"aob_code验证：{modifier.aob_code} 验证失败")
            # 尝试修复
            try:
                is_fixed = True
                if reg.get("status") is None:
                    # 这可能是游戏被注入过，然后程序崩溃被重新拉起来了，导致注册表记录丢失。
                    # 直接还原注入点
                    LOG.warning(f"尝试还原注入点修复")
                    # 目前对于含有 通配符 的修不了。因为第一次aob就校验不过时， restore_code 还没生成。
                    for i in AOB_WILDCARD:
                        if i in modifier.aob_code:
                            raise AobError(f"修复失败：aob_code含有通配符 {i}")
                    else:
                        # BUG 目前验证逻辑有错误，就算失败了也会直接改代码，这是因为restore_code 没有做值验证。
                        # FIXME 应该判断是不是作为 jmp 指令，如果是jmp指令，则很有可能是被注入过，这时候就应该前往注入点，然后看看那边的码和我的注入码对不对
                        __mode_restore(False)
            except Exception as e:
                LOG.error(f"【游戏修改器-服务层】[code:000]aob_code验证失败，修复失败：{e}")
                respond.code = 000
                respond.msg = "[code:000]修改项配置异常"
                return respond

    if reg.get("status") is None and not is_fixed:
        reg["status"] = 0  # 0是当前的状态为“还原”
    elif is_fixed:
        reg["status"] = 1  # 1是当前的状态为“注入”

    if reg["status"] == 0:
        # 进入注入模式
        __mode_injection()
    else:
        # 进入还原模式
        __mode_restore()

    return respond


@log_decorator(__name__)
def memory_modify(process_id: int, modifier: ModeMemoryOperation, respond: GamehelperRespond, bit_64: bool) -> GamehelperRespond:
    '''
    修改内存数据

    Args:
        process_id (int): 进程id
        modifer (ModeMemoryOperation): 修改项实例
        respond (GamehelperRespond): 响应实例
        bit_64 (bool): 是否64位
        ptr_dict (dict): 指针字典

    Returns:
        GamehelperRespond: 响应实例

    '''
    # 预处理
    # 全小写
    # __item_lower(modifier)

    # 取回注册信息
    reg = modifier.reg

    process_memory_range = __get_or_set_process_memory_range(process_id, reg)

    pm = pymem.Pymem(process_id)

    # 计算偏移
    if reg.get("memory_base_address") is None:  # PERF 通过上面已经扫的地址计算偏移
        reg["memory_base_address"] = memory.get_module_base_address(
            process_id, modifier.base_module) + int(modifier.base_offset, 16)
    base_address = reg["memory_base_address"]

    offset_array = modifier.offset_array

    cursor_len = 8 if bit_64 else 4  # 指针长度
    # 这里读取最初的指针指向
    memory_address = memory.get_memory_value(
        process_id, base_address, "bytes", length=cursor_len, pm=pm)  # 多级指针必然是8字节类型
    memory_address = int.from_bytes(memory_address, "little")

    LOG.debug(f"最初的指针指向: {memory_address}，{hex(memory_address)}")

    if len(offset_array) != 0:
        # 处理多级指针，最后一个指向的就是真实的内存地址
        # 截取出最后一个指针的偏移，因为那里就是目标地址
        goal = offset_array[-1]
        offset_array = offset_array[:-1]
        for i in offset_array:
            memory_address = memory.get_memory_value(
                process_id, memory_address + int(i, 16), "bytes", cursor_len, pm=pm)
            memory_address = int.from_bytes(memory_address, "little")
            LOG.debug(f"偏移 {i} 后指针指向: {hex(memory_address)}")

        LOG.debug(f"最终偏移: {goal}")
        real_address = memory_address + int(goal, 16)
    else:
        # 判断 offset_array 为空的特殊情况 即不需要偏移就能取到内存的情况
        LOG.debug(f"offset_array 为空，直接读取内存数据")
        real_address = reg["memory_base_address"]

    if modifier.type_extend_length is not None:
        type_extend_length = modifier.type_extend_length
    else:
        type_extend_length = None

    if modifier.type_extend_encoding is not None:
        type_extend_encoding = modifier.type_extend_encoding
    else:
        type_extend_encoding = None

    if modifier.type_extend_ctype is not None:
        type_extend_ctype = modifier.type_extend_ctype
    else:
        type_extend_ctype = None

    LOG.debug(f"最终指针指向: {hex(real_address)}")
    # 读取内存数据
    memory_value = memory.get_memory_value(
        process_id, real_address, modifier.memory_type,
        length=type_extend_length,
        encoding=type_extend_encoding,
        ctype=type_extend_ctype,
        pm=pm)

    old_value = memory_value
    LOG.debug(
        f"在{hex(memory_address)}的内存数据: {int.from_bytes(memory_value, 'little')}")

    if modifier.arithmetic_operation is not None:
        # --- 1. 解码 (Decode) ---
        # 将 memory_value 和 modifier.new_value 都转换为数值
        try:
            operand1 = None
            operand2 = None
            match modifier.memory_type:
                case "int":
                    # 假设整数是带符号的，这更通用。如果无符号，请改为 signed=False
                    operand1 = int.from_bytes(
                        memory_value, "little", signed=True)
                    operand2 = int(modifier.new_value, 16)
                case "float":
                    operand1 = struct.unpack('<f', memory_value)[0]
                    # 当操作类型是 float 时，将 modifier.value 也解析为 float
                    operand2 = float(modifier.new_value)
                case "double":
                    operand1 = struct.unpack('<d', memory_value)[0]
                    operand2 = float(modifier.new_value)
                case "bytes":  # BUG 只支持整数
                    operand1 = bytes.hex(memory_value)
                    operand2 = hex(int(modifier.new_value, 16))
                case _:
                    LOG.error(
                        f"【游戏修改器-服务层】[code:000]不支持的内存类型: {modifier.memory_type}")
                    respond.code = 000
                    respond.msg = f"[code:000]修改项配置异常"
                    return respond
        except (ValueError, struct.error) as e:
            LOG.error(f"【游戏修改器-服务层】[code:000]算术解码失败: {e}")
            respond.code = 000
            respond.msg = f"[code:000]修改项配置异常"
            return respond

        # --- 2. 准备操作数 (Prepare Operands) ---
        # 如果 reverse 为 True，则交换两个操作数
        if modifier.arithmetic_reverse:
            operand1, operand2 = operand2, operand1

        # --- 3. 运算 (Compute) ---
        result = None
        match modifier.arithmetic_operation:
            case "add":
                result = operand1 + operand2
            case "sub":
                result = operand1 - operand2
            case "mul":
                result = operand1 * operand2
            case "div":
                if operand2 == 0:
                    LOG.error(f"【游戏修改器-服务层】[code:000]除数不能为零")
                    respond.code = 000
                    respond.msg = "[code:000]除数不能为零"
                    return respond
                # 如果是整数除法，使用 // 保持类型一致性
                if modifier.memory_type == "int":
                    result = operand1 // operand2
                else:
                    result = operand1 / operand2
            case _:
                LOG.error(
                    f"【游戏修改器-服务层】[code:422]不支持的运算类型: {modifier.arithmetic_operation}")
                respond.code = 422
                respond.msg = f"[code:422]不支持的运算类型: {modifier.arithmetic_operation}"
                return respond

        # --- 4. 编码 (Encode) ---
        # 将运算结果根据原始类型转换回字节
        try:
            match modifier.memory_type:
                case "int":
                    # 确保结果在可表示范围内，并转换回字节
                    memory_value = result.to_bytes(
                        cursor_len, "little", signed=True)
                case "float":
                    memory_value = struct.pack('<f', result)
                case "double":
                    memory_value = struct.pack('<d', result)
        except OverflowError:
            LOG.error(
                f"【游戏修改器-服务层】[code:413]运算结果 '{result}' 超出 {cursor_len} 字节的表示范围")
            respond.code = 413
            respond.msg = f"[code:413]运算结果 '{result}' 超出 {cursor_len} 字节的表示范围"
            return respond
    else:
        match modifier.memory_type:
            case "int":
                memory_value = int(modifier.new_value)
            case "float":
                memory_value = float(modifier.new_value)
            case "double":
                memory_value = float(modifier.new_value)
            case "bytes":
                memory_value = modifier.new_value
            case _:
                LOG.error(
                    f"【游戏修改器-服务层】[code:422]不支持的内存类型: {modifier.memory_type}")
                respond.code = 422
                respond.msg = f"[code:422]不支持的内存类型: {modifier.memory_type}"
                return respond
    # 写入内存数据
    result = memory.write_memory_value(
        process_id, real_address, memory_value,
        pm=pm)

    if result:
        respond.code = 200
        respond.state = 1
        respond.msg = f"[code:200]success, old_value: {old_value}, new_value: {memory_value}"
        return respond
    else:
        LOG.error(f"【游戏修改器-服务层】[code:000]写入内存失败")
        respond.code = 000
        respond.msg = "[code:000]重写数据失败"
        return respond


def memory_lock(process_id: int, modifier: ModeMemoryOperation, respond: GamehelperRespond) -> GamehelperRespond:
    '''
    锁定一串内存的数据
    #TODO 单独开一个监听进程，用于统一监听并修改内存数据。
    Args:
        process_id (int): 进程id
        modifer (ModeMemoryOperation): 修改项实例
        respond (GamehelperRespond): 响应实例

    Returns:
        GamehelperRespond: 响应实例
    '''

    pass


LOG.debug("game_helper 服务导入初始化完成")
