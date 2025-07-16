from app.utils import type_analysis
from app.utils.log import LOG, log_decorator
from app.models.game_helper import *

import app.utils.memory as memory
import app.utils.injection as injection
import app.utils.compilation as compilation

from app.config import *

from pymem import exception

LOG.debug("game_helper 服务导入初始化")


def __item_lower(item: mode_injection):
    for i in range(len(item.injection_code)):
        item.injection_code[i] = item.injection_code[i].lower()


def __convert_hex_structure(hex_str, align_bit=16):
    '''
    将"0x1020304"转化成 类似 "04030201" 这样的字符串

    Args:
        hex_str: str 16进制字符串
        align_bit: int | None 字节对齐位数，默认16
    Returns:
    '''
    hex_str = hex_str.lower().replace('0x', '')
    if len(hex_str) % 2 != 0:
        hex_str = '0' + hex_str
    reversed_bytes = [hex_str[i:i+2] for i in range(0, len(hex_str), 2)][::-1]
    reversed_str = ''.join(reversed_bytes)
    # 在右侧补0至总长度为16位
    result = reversed_str.ljust(align_bit, '0')
    return result.lower()


# def code_injection_32(item: mode_injection, respond: mode_injection_respond):
#     # BUG 如果是异步执行，在执行这段函数时，这里如果被其他地方修改，可能会导致bug
#     compilation.DEFAULT_MODE = "32"

#     # PERF 应该有一个接口一键提前注册了，这样修改生效会快一点。但是这里仍然保留自动注册，是为了防止那个接口出问题。
#     # 注册id
#     id = f"{item.process_name}_{item.id}"
#     respond.id = id

#     if GAME_HELPER_CHANGE_DICT.get(id) == None:
#         GAME_HELPER_CHANGE_DICT[id] = {}

#     LOG.debug(f"get item: {item}")

#     # 预处理
#     # 全小写
#     __item_lower(item)

#     # 处理注入代码为机器码的16进制表示字符串
#     # BUG 这个处理的太早了，应该往后一些才处理

#     # 取得进程ID
#     if GAME_HELPER_CHANGE_DICT[id].get("process_id") == None:
#         try:
#             GAME_HELPER_CHANGE_DICT[id]["process_id"] = memory.get_process_id(
#                 item.process_name)
#         except exception.ProcessError as e:
#             respond.code = 500
#             respond.msg = "game process not found"
#             return respond

#     process_id = GAME_HELPER_CHANGE_DICT[id]["process_id"]

#     # 处理注入点，记录在注册id里
#     # 如果不存在address的记录，则尝试寻找aob_code
#     if GAME_HELPER_CHANGE_DICT[id].get("injection_address") == None:
#         GAME_HELPER_CHANGE_DICT[id]["injection_address"] = memory.get_address_by_aob(
#             process_id, item.aob_code)
#     injection_address = GAME_HELPER_CHANGE_DICT[id]["injection_address"]

#     # 判断是否拥有 restore_code 字段
#     if item.restore_code == None:
#         '''
#         获取注入点的那条指令，x86 一条指令最长15字节
#         因此为确保读取到确保能至少读到n条指令
#         至少读取n*15字节
#         '''
#         # 第一条指令就是 jmp 的情况
#         machine_code = memory.get_memory_bytes(
#             process_id, injection_address, 30)
#         disassembled_code = compilation.disassemble_code(
#             injection_address, machine_code)
#         LOG.debug(f"disassembled_code: {disassembled_code}")
#         if "jmp" in disassembled_code[injection_address]:
#             # 将这条指令用nop替换掉
#             machine_code = compilation.merge_machine_code(
#                 [disassembled_code[injection_address]])
#             injection.injection_code(
#                 process_id, injection_address, b"\x90"*int(len(machine_code)/2))

#         # 最多读取一定字节，防止无限循环
#         max_bytes = 3000
#         start_address = int(injection_address, 16)
#         item.restore_code = []
#         machine_code_array = bytearray()
#         flag_found = False
#         while max_bytes > 0:
#             machine_code = memory.get_memory_bytes(
#                 process_id, start_address, 15)

#             machine_code_array.extend(machine_code)

#             # 汇编机器码
#             disassembled_code = compilation.disassemble_code(
#                 int(injection_address, 16), machine_code_array)

#             # LOG.debug(f"disassembled_code: {disassembled_code}")

#             # 判断终止
#             for i in disassembled_code:
#                 if "jmp" in disassembled_code[i] or "ret" in disassembled_code[i]:
#                     # BUG 如果期间有jne等条件跳转，跳转越过了这个指令，就会导致BUG，这时候要在配置文件里写上还原指令
#                     LOG.debug(f"jmp found at {i},{disassembled_code[i]}")
#                     flag_found = True

#                     # 如果 item.end_jmp.address 不存在，则记下 这条 jmp 指令，包含其地址
#                     if item.end_jmp.address == "":
#                         item.end_jmp.address = i
#                         item.end_jmp.code = [disassembled_code[i]]
#                         LOG.debug(f"item.end_jmp: {item.end_jmp}")

#                     # 根据jmp地址裁去machine_code_array 多余的字节
#                     tmp_offset = int(i, 16) - int(injection_address, 16)
#                     LOG.debug(f"tmp_offset: {tmp_offset}")
#                     LOG.debug(f"raw machine_code_array: {machine_code_array}")
#                     machine_code_array = machine_code_array[:tmp_offset]
#                     LOG.debug(f"machine_code_array: {machine_code_array}")

#                     break
#                 else:
#                     pass

#             if flag_found:
#                 for i in disassembled_code:
#                     item.restore_code.append(disassembled_code[i])
#                 break

#             start_address += 15
#             max_bytes -= 15

#         # 如果 restore_code 为空，则说明没有找到 jmp 指令，则直接返回错误
#         if len(item.restore_code) == 0:
#             respond.code = 400
#             respond.msg = "自动寻找结束点失败，没找到jmp指令"
#             return respond

#     else:
#         pass

#     GAME_HELPER_CHANGE_DICT[id]["restore_code"] = machine_code_array

#     if GAME_HELPER_CHANGE_DICT[id].get("stauts") == None:
#         GAME_HELPER_CHANGE_DICT[id]["stauts"] = 0

#     # 依据注册内容进行注入/还原
#     if GAME_HELPER_CHANGE_DICT[id]["stauts"] == 0:

#         # 清理注入点
#         # 获取原始机器码的长度
#         raw_machine_code_len = int(
#             len(GAME_HELPER_CHANGE_DICT[id]["restore_code"]))

#         # 从注入点开始填充 nop 指令
#         injection.injection_code(
#             process_id, injection_address, b"\x90"*raw_machine_code_len)

#         # 添加 跳回 item.end_jmp 的jmp指令 到注入代码结尾
#         if item.end_jmp.address != "":
#             # 编译成机器码（假地址占位）
#             tmp_endjmp = "jmp 0x000000"

#             # 添加至注入代码中
#             item.injection_code.append(tmp_endjmp)
#         else:
#             # 如果是空的，肯定是之前有什么地方错了
#             respond.code = 400
#             respond.msg = "end_jmp.address 字段不能为空"
#             return respond

#         LOG.debug(f"raw item.injection_code: {item.injection_code}")
#         item.injection_code = compilation.merge_machine_code(
#             item.injection_code)
#         LOG.debug(f"item.injection_code: {item.injection_code}")

#         # 申请注入代码的内存
#         injection_code_len = int(len(item.injection_code)/2)
#         LOG.debug(f"injection_code_len: {injection_code_len}")
#         injection_mem = memory.allocate_memory(
#             process_id, injection_code_len)

#         GAME_HELPER_CHANGE_DICT[id]["injection_address"] = injection_mem[0]

#         # 清理申请空间
#         injection.injection_code(
#             process_id, injection_mem[0], b"\x90"*injection_code_len)

#         # 计算偏移地址
#         # 还原 item.injection_code 为汇编码
#         LOG.debug(
#             f"injection_mem[0] = {injection_mem[0]}, {int(injection_mem[0],16)}")
#         tmp_byte_list = [int(item.injection_code[i:i+2], 16)
#                          for i in range(0, len(item.injection_code), 2)]
#         tmp_bytearray = bytearray(tmp_byte_list)

#         item.injection_code = compilation.disassemble_code(
#             int(injection_mem[0], 16), tmp_bytearray)

#         # BUG 目前只处理 遇见的第一条 jmp，其他跳转还需额外处理
#         tmp_list = []
#         flag_first_jmp = False
#         for i in item.injection_code:
#             if "jmp" in item.injection_code[i] and not flag_first_jmp:
#                 flag_first_jmp = True
#                 # 计算目标地址T
#                 x1 = int(item.end_jmp.address, 16)
#                 x2 = int(i, 16)
#                 LOG.debug(f"x1: {x1},{hex(x1)}; x2: {x2},{hex(x2)}")

#                 T = x1 - x2
#                 LOG.debug(f"x1-x2=T= {T},{hex(T)}")

#                 item.injection_code[i] = f"jmp {hex(T)}"

#             tmp_list.append(item.injection_code[i])
#         item.injection_code = tmp_list

#         LOG.debug(f"raw item.injection_code: {item.injection_code}")
#         item.injection_code = compilation.merge_machine_code(
#             item.injection_code)
#         LOG.debug(f"item.injection_code: {item.injection_code}")

#         # 注入点设置跳转
#         x1 = int(injection_address, 16)
#         x2 = int(injection_mem[0], 16)
#         tmp_offset = x2 - x1
#         tmp_jmp = f"jmp {tmp_offset}"
#         tmp_jmp = compilation.merge_machine_code([tmp_jmp])

#         injection.injection_code(
#             process_id, injection_address, tmp_jmp)

#         # 注入代码
#         injection.injection_code(
#             process_id, injection_mem[0], item.injection_code)

#         # 修改注册状态
#         GAME_HELPER_CHANGE_DICT[id]["stauts"] = 1

#         respond.code = 200
#         respond.msg = "success"
#         respond.state = True if GAME_HELPER_CHANGE_DICT[id]["stauts"] == 1 else False
#         return respond
#     else:
#         # 不是注入状态就还原
#         LOG.debug(f"restore injection: {GAME_HELPER_CHANGE_DICT[id]}")
#         LOG.debug(
#             f"restore_code:{GAME_HELPER_CHANGE_DICT[id]['restore_code']}")

#         injection.injection_code(
#             process_id, injection_address, GAME_HELPER_CHANGE_DICT[id]["restore_code"])

#         GAME_HELPER_CHANGE_DICT[id]["stauts"] = 0

#         respond.code = 200
#         respond.msg = "success"
#         respond.state = False if GAME_HELPER_CHANGE_DICT[id]["stauts"] == 0 else True
#         return respond


# TODO 整理复用代码
def code_injection_64(item: mode_injection, respond: mode_injection_respond):
    # BUG 如果是异步执行，在执行这段函数时，这里如果被其他地方修改，可能会导致bug
    compilation.DEFAULT_MODE = "64"

    # 注册id
    id = f"{item.process_name}_{item.id}"
    respond.id = id

    if GAME_HELPER_CHANGE_DICT.get(id) == None:
        GAME_HELPER_CHANGE_DICT[id] = {}

    LOG.debug(f"get item: {item}")
    # 预处理
    # 全小写
    __item_lower(item)

    # 处理注入代码为机器码的16进制表示字符串
    # BUG 这个处理的太早了，应该往后一些才处理

    # 取得进程ID
    if GAME_HELPER_CHANGE_DICT[id].get("process_id") == None:
        try:
            GAME_HELPER_CHANGE_DICT[id]["process_id"] = memory.get_process_id(
                item.process_name)
        except exception.ProcessError as e:
            respond.code = 500
            respond.msg = "game process not found"
            return respond

    process_id = GAME_HELPER_CHANGE_DICT[id]["process_id"]

    # 处理注入点，记录在注册id里
    # 如果不存在address的记录，则尝试寻找aob_code
    if GAME_HELPER_CHANGE_DICT[id].get("restore_address") == None:
        GAME_HELPER_CHANGE_DICT[id]["restore_address"] = memory.get_address_by_aob(
            process_id, item.aob_code)

    restore_address = GAME_HELPER_CHANGE_DICT[id]["restore_address"]
    LOG.debug(f"restore_address: {restore_address}")

    if GAME_HELPER_CHANGE_DICT[id].get("stauts") == None:
        GAME_HELPER_CHANGE_DICT[id]["stauts"] = 0

    # 判断是否拥有 restore_code 字段
    if item.restore_code == None and GAME_HELPER_CHANGE_DICT[id]["stauts"] == 0:
        '''
        获取注入点的那条指令，x86 一条指令最长15字节
        因此为确保读取到确保能至少读到n条指令
        至少读取n*15字节
        '''
        # 第一条指令就是 jmp 的情况
        machine_code = memory.get_memory_bytes(
            process_id, restore_address, 30)
        disassembled_code = compilation.disassemble_code(
            restore_address, machine_code)
        LOG.debug(f"disassembled_code: {disassembled_code}")
        if "jmp" in disassembled_code[restore_address]:
            # 将这条指令用nop替换掉
            machine_code = compilation.merge_machine_code(
                [disassembled_code[restore_address]])
            injection.injection_code(
                process_id, restore_address, b"\x90"*int(len(machine_code)/2))

        # 最多读取一定字节，防止无限循环
        max_bytes = 3000
        start_address = int(restore_address, 16)
        item.restore_code = []
        machine_code_array = bytearray()
        flag_found = False
        while max_bytes > 0:
            machine_code = memory.get_memory_bytes(
                process_id, start_address, 15)

            machine_code_array.extend(machine_code)

            # 汇编机器码
            disassembled_code = compilation.disassemble_code(
                restore_address, machine_code_array)

            # LOG.debug(f"disassembled_code: {disassembled_code}")

            # 判断终止
            for i in disassembled_code:
                if "jmp" in disassembled_code[i] or "ret" in disassembled_code[i]:
                    # BUG 如果期间有jne等条件跳转，跳转越过了这个指令，就会导致BUG，这时候要在配置文件里写上还原指令
                    LOG.debug(f"jmp found at {i},{disassembled_code[i]}")
                    flag_found = True

                    # 如果 item.end_jmp.address 不存在，则记下 这条 jmp 指令，包含其地址
                    if item.end_jmp.address == "":
                        item.end_jmp.address = i
                        item.end_jmp.code = [disassembled_code[i]]
                        LOG.debug(f"item.end_jmp: {item.end_jmp}")

                    # 根据jmp地址裁去machine_code_array 多余的字节
                    tmp_offset = int(i, 16) - int(restore_address, 16)
                    LOG.debug(f"tmp_offset: {tmp_offset}")
                    LOG.debug(f"raw machine_code_array: {machine_code_array}")
                    machine_code_array = machine_code_array[:tmp_offset]
                    LOG.debug(f"machine_code_array: {machine_code_array}")

                    break
                else:
                    pass

            if flag_found:
                for i in disassembled_code:
                    item.restore_code.append(disassembled_code[i])
                break

            start_address += 15
            max_bytes -= 15

        # 如果 restore_code 为空，则说明没有找到 jmp 指令，则直接返回错误
        if len(item.restore_code) == 0:
            respond.code = 400
            respond.msg = "自动寻找结束点失败，没找到jmp指令"
            return respond

    else:
        pass
    if GAME_HELPER_CHANGE_DICT[id].get("restore_code") == None:
        GAME_HELPER_CHANGE_DICT[id]["restore_code"] = machine_code_array

    # 依据注册内容进行注入/还原
    if GAME_HELPER_CHANGE_DICT[id]["stauts"] == 0:
        # 假编译，获得指令长度
        # LOG.debug(f"item.injection_code 假编译，获得指令长度")
        # tmp_injection_code = compilation.merge_machine_code(item.injection_code)
        # LOG.debug(f"tmp_injection_code: {tmp_injection_code}")

        # 添加 跳回 item.end_jmp 的jmp指令 到注入代码结尾
        if item.end_jmp.address != "":
            # 添加至注入代码中
            item.injection_code.append("FF2500000000")
            item.injection_code.append(
                f"{__convert_hex_structure(restore_address)}")
        else:
            # 如果是空的，肯定是之前有什么地方错了
            respond.code = 400
            respond.msg = "end_jmp.address 字段不能为空"
            return respond

        # 假编译
        LOG.debug(f"假编译")
        tmp_injection_code = compilation.merge_machine_code(
            item.injection_code)

        # 申请注入代码的内存
        injection_code_len = int(len(tmp_injection_code)/2) + 8
        LOG.debug(f"injection_code_len: {injection_code_len}")
        injection_mem = memory.allocate_memory(
            process_id, injection_code_len, restore_address)

        # GAME_HELPER_CHANGE_DICT[id]["injection_address"] = injection_mem[0]

        # 清理申请空间
        injection.injection_code(
            process_id, injection_mem[0], b"\x90"*injection_code_len)

        # BUG 如果原代码太短，则会破坏原代码之外的代码
        LOG.debug("注入点设置跳转")
        tmp_jmp = []
        tmp_offset = "00000000"
        tmp_jmp.append(f"FF25{tmp_offset}")
        tmp_jmp.append(f"{__convert_hex_structure(injection_mem[0])}")

        tmp_jmp_len = len(compilation.merge_machine_code(tmp_jmp))

        # 判断跳转是否比原代码长
        if tmp_jmp_len > int(restore_address, 16)-int(item.end_jmp.address, 16):
            # 如果长，则额外添加原来的跳转,即不从注入点跳回去了。
            LOG.debug(f"跳转的jmp比原代码长。")
            for i in item.end_jmp.code:
                # 如果 i 是以jmp 0x开头的,则直接将地址转换成机器码
                if "jmp 0x" in i:
                    # 获取小端序地址
                    i = i.replace("jmp ", "")
                    i = __convert_hex_structure(i)

                    # 修正跳转
                    i = f"FF2500000000{i}"
                    item.injection_code.insert(-2, i)

                    # 原跳转的机器码
                    i = memory.get_memory_bytes(
                        process_id, item.end_jmp.address, 8)
                    GAME_HELPER_CHANGE_DICT[id]["restore_code"].extend(i)
                else:
                    item.injection_code.insert(-2, i)

                    i = compilation.merge_machine_code([i])
                    GAME_HELPER_CHANGE_DICT[id]["restore_code"].extend(
                        bytearray.fromhex(i))

        else:
            pass

        LOG.debug("清理注入点")
        # 清理注入点
        # 获取原始机器码的长度
        raw_machine_code_len = int(
            len(GAME_HELPER_CHANGE_DICT[id]["restore_code"]))

        LOG.debug("从注入点开始填充 nop 指令")
        # 从注入点开始填充 nop 指令
        injection.injection_code(
            process_id, restore_address, b"\x90"*raw_machine_code_len)

        tmp_jmp = compilation.merge_machine_code(tmp_jmp)
        # 注入代码
        injection.injection_code(
            process_id, restore_address, tmp_jmp)

        LOG.debug(f"真实编译")
        LOG.debug(f"raw item.injection_code: {item.injection_code}")
        item.injection_code = compilation.merge_machine_code(
            item.injection_code)
        LOG.debug(f"item.injection_code: {item.injection_code}")

        # 注入代码
        injection.injection_code(
            process_id, injection_mem[0], item.injection_code)

        # 修改注册状态
        GAME_HELPER_CHANGE_DICT[id]["stauts"] = 1

        respond.code = 200
        respond.msg = "success"
        respond.state = True if GAME_HELPER_CHANGE_DICT[id]["stauts"] == 1 else False
        return respond

    else:
        # 不是注入状态就还原
        LOG.debug(f"restore injection: {GAME_HELPER_CHANGE_DICT[id]}")
        LOG.debug(
            f"restore_code:{GAME_HELPER_CHANGE_DICT[id]['restore_code']}")

        injection.injection_code(
            process_id, restore_address,
            GAME_HELPER_CHANGE_DICT[id]["restore_code"])

        GAME_HELPER_CHANGE_DICT[id]["stauts"] = 0

        respond.code = 200
        respond.msg = "success"
        respond.state = False if GAME_HELPER_CHANGE_DICT[id]["stauts"] == 0 else True
        return respond


@log_decorator(".services.game_helper")
def code_injection(item: mode_injection, respond:    mode_injection_respond, bit_64: bool):
    @log_decorator(".services.game_helper.__mode_injection")
    def __mode_injection():
        # 实际内存分配中根本不可能找到超过长度为16的连续CC，所以还是需要申请内存空间。

        # 获取模块的结束地址
        # 确定存在这个模块
        for i in process_memory_range:
            if item.module == i["ModuleName"]:
                target_address = int(i["EndAddress"], 16)  # 申请内存空间的目标地址
                break
        else:
            respond.code = 400
            respond.msg = "ModuleName未找到"
            return respond

        # 预估注入代码的长度
        # 添加跳转回来的代码
        item.injection_code.append("jmp 00000000")
        injection_code_len = len(compilation.merge_machine_code(
            item.injection_code))

        # 申请内存空间
        memory_step = 512 * 1024  # 步长为512kb
        allocation_address = None
        count = 0  # 尝试次数
        max_count = 20  # 最大尝试次数
        while allocation_address is None and count < max_count:
            count += 1
            target_address += memory_step  # 不断往前步进
            allocation_address = memory.allocate_memory_near(
                process_id,
                target_address,
                injection_code_len)
        if max_count == count:
            respond.code = 400
            respond.msg = "申请内存空间失败"
            return respond

        # 计算偏移
            # -4 是因为E9指令的长度为5
            # +5是为了跳回去的地址要在跳过来的e9指令后面，防止死循环
            # 因为是往前跳，所以是注入点减去申请内存地址
        # tmp_offset = (injection_point+5) - (allocation_address[1]-4)

        # 设置跳转到申请内存的代码
        # 计算偏移
        # LOG.debug(f"注入点: {injection_point}, 申请内存地址: {allocation_address[0]}")
        # tmp_offset =   # -injection_point

        jump_code = [f"jmp {allocation_address[0]}"]
        jump_code = compilation.merge_machine_code(jump_code, injection_point)
        item.restore_code = compilation.merge_machine_code(item.restore_code)

        x = len(item.restore_code)-len(jump_code)  # 长度差值
        if x < 0:
            respond.code = 400
            respond.msg = "restore_code长度不足"
            return respond
        jump_code = jump_code + b"\x90"*(x)

        # 重写跳转指令
        item.injection_code[-1] = f"jmp {injection_point + len(jump_code)}"

        # 注入代码
        injection.injection_code(
            process_id,
            injection_point,
            jump_code)

        item.injection_code = compilation.merge_machine_code(
            item.injection_code,
            allocation_address[0]+injection_code_len - 5)
        injection.injection_code(
            process_id,
            allocation_address[0],
            item.injection_code)

        respond.code = 200
        respond.msg = "success"
        respond.state = 1
        return respond

    @log_decorator(".services.game_helper.__mode_restore")
    def __mode_restore():
        pass

    if bit_64:
        compilation.DEFAULT_MODE = "64"
    else:
        compilation.DEFAULT_MODE = "32"

    # 注册id
    id = f"{item.process_name}_{item.id}"
    # 原先id不用md5，为了防止重名，所以添加前缀
    # respond.id = id
    respond.id = item.id

    # 给注册表取别名
    reg = GAME_HELPER_CHANGE_DICT
    if reg.get(id) == None:
        reg[id] = {}

    # 预处理
    # 全小写
    __item_lower(item)

    # 取得进程id
    if reg[id].get("process_id") == None:
        try:
            reg[id]["process_id"] = memory.get_process_id(
                item.process_name)
        except exception.ProcessError as e:
            respond.code = 500
            respond.msg = "游戏进程未找到"
            return respond
    process_id = reg[id]["process_id"]

    # 处理注入点，记录在注册id里
    # 如果不存在address的记录，则尝试寻找
    if reg[id].get("injection_point") is None:
        reg[id]["injection_point"] = memory.get_module_base_address(
            process_id, item.module) + int(item.offset, 16)
    injection_point = reg[id]["injection_point"]

    # 根据aob_code验证注入点是否正确
    if item.aob_code != None:
        item.aob_code = type_analysis.bytearray_check(item.aob_code)
        # 获取aob_code 的长度
        aob_code_len = len(item.aob_code)
        # 从注入点开始读取aob_code_len个字节
        check_code = memory.get_memory_bytes(
            process_id, injection_point, aob_code_len)
        # 验证aob_code是否正确
        if check_code != item.aob_code:
            LOG.error(
                f"aob_code验证失败，注入点: {injection_point}, aob_code: {item.aob_code}, check_code: {check_code}")
            respond.code = 400
            respond.msg = "aob_code验证失败"
            return respond

    if reg[id].get("status") == None:
        reg[id]["status"] = 0
    status = reg[id]["status"]

    # 获取进程的内存范围，计入注册表
    if reg[id].get("process_memory_range") == None:
        reg[id]["process_memory_range"] = memory.get_process_memory_range(
            process_id)
    process_memory_range = reg[id]["process_memory_range"]

    if status == 0:
        # 注入模式
        __mode_injection()
    else:
        # 还原模式
        __mode_restore()

    # respond.code = 200
    # respond.msg = "success"
    return respond


LOG.debug("game_helper 服务导入初始化完成")
