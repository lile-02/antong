from app.utils import type_analysis
from app.utils.log import LOG, log_decorator
from app.models.game_helper import *

import app.utils.memory as memory
import app.utils.injection as injection
import app.utils.compilation as compilation

from app.config import *

from pymem import exception

LOG.debug("game_helper 服务导入初始化")


@log_decorator(".services.game_helper.")
def __item_lower(item: mode_injection):
    for i in range(len(item.injection_code)):
        item.injection_code[i] = item.injection_code[i].lower()

# BUG 如果失败了不应该记录缓存


@log_decorator(".services.game_helper")
def code_injection(item: mode_injection, respond:    mode_injection_respond, bit_64: bool):
    @log_decorator(".services.game_helper.__mode_injection")
    def __mode_injection():
        # 如果注册表里没有记录，则申请内存空间，并新增记录
        if reg[id].get("allocation_address") is None:
            # 确定存在这个模块并获取模块的结束地址
            for i in process_memory_range:
                if item.module == i["ModuleName"]:
                    target_address = int(i["EndAddress"], 16)  # 申请内存空间的目标地址
                    break
                else:  # 这行else 不能删，不然自动格式可能会把for else结构改成if else结构
                    continue
            else:
                respond.code = 400
                respond.msg = "ModuleName未找到"
                return respond

            # 预留添加跳转回来的代码，以便正确预估注入代码的长度
            item.injection_code.append("jmp 00000000")
            injection_code_len = len(compilation.merge_machine_code(
                item.injection_code))

            # 申请内存空间，如果申请失败就往前步进重新申请
            memory_step = 1024 * 1024  # 步长为1MB
            count = 0  # 尝试次数
            max_count = 128  # 最大尝试次数
            while reg[id].get("allocation_address") is None and count < max_count:
                count += 1
                target_address += memory_step  # 不断往前步进
                reg[id]["allocation_address"] = memory.allocate_memory_near(
                    process_id,
                    target_address,
                    injection_code_len)
            if max_count == count:
                LOG.error(f"达到最大步长，申请内存空间失败")
                respond.code = 400
                respond.msg = "达到最大步长，申请内存空间失败"
                return respond
            allocation_address = reg[id]["allocation_address"]

            # 重写跳转指令
            item.injection_code[-1] = f"jmp {injection_point + 5}"

            item.injection_code = compilation.merge_machine_code(
                item.injection_code,
                allocation_address[0]+injection_code_len - 5)
            injection.injection_code(
                process_id,
                allocation_address[0],
                item.injection_code)
        allocation_address = reg[id]["allocation_address"]

        jump_code = [f"jmp {allocation_address[0]}"]
        jump_code = compilation.merge_machine_code(jump_code, injection_point)
        item.restore_code = compilation.merge_machine_code(item.restore_code)

        x = len(item.restore_code)-len(jump_code)  # 长度差值
        if x < 0:
            respond.code = 400
            respond.msg = "restore_code长度不足"
            return respond
        jump_code = jump_code + b"\x90"*(x)
        # 注入代码
        injection.injection_code(
            process_id,
            injection_point,
            jump_code)

        respond.code = 200
        respond.msg = "success"
        reg[id]["status"] = 1
        respond.state = reg[id]["status"]
        return respond

    @log_decorator(".services.game_helper.__mode_restore")
    def __mode_restore(should_respond=True):
        '''
        Args:
            should_respond (bool): 是否返回响应。如果用于注入点修复相关的代码，则不需要返回响应。

        Returns:
            Optinal[mode_injection_respond]
        '''
        item.restore_code = compilation.merge_machine_code(item.restore_code)
        # 注入代码
        injection.injection_code(
            process_id,
            injection_point,
            item.restore_code)

        reg[id]["status"] = 0
        if should_respond:
            respond.code = 200
            respond.msg = "success"
            respond.state = reg[id]["status"]
            return respond
        else:
            return None

    if bit_64:
        compilation.DEFAULT_MODE = "64"
    else:
        compilation.DEFAULT_MODE = "32"

    # 注册id
    # FIXME 这里的判断可能有问题。因为发现传入了其他的process_name，还会沿用上一个process_name的记录
    id = f"{item.process_name}_{item.id}"
    # 原先id不用md5，为了防止重名，所以添加前缀
    # respond.id = id
    respond.id = item.id

    # 给注册表取别名
    reg = GAME_HELPER_CHANGE_DICT
    if reg.get(id) is None:
        reg[id] = {}

    # 预处理
    # 全小写
    __item_lower(item)

    # 取得进程id
    if reg[id].get("process_id") is None:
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
    # 需要验证aob_code的情况
    # - 第一次注入前
    # - 现在是还原状态
    check_need_aob_code = reg[id].get(
        "status") == None or reg[id].get("status") == 0
    if item.aob_code != None and check_need_aob_code:
        item.aob_code = type_analysis.bytearray_check(item.aob_code)
        # 获取aob_code 的长度
        aob_code_len = len(item.aob_code)
        # 从注入点开始读取aob_code_len个字节
        check_code = memory.get_memory_bytes(
            process_id, injection_point, aob_code_len)
        # 验证aob_code是否正确
        if check_code != item.aob_code:
            LOG.warning(
                f"aob_code验证失败，注入点: {injection_point}, aob_code: {item.aob_code}, check_code: {check_code}")
            LOG.warning(f"尝试自动修复")
            try:
                if reg[id].get("status") == None:
                    # 这可能是游戏被注入过，然后程序崩溃被重新拉起来了，导致注册表记录丢失。
                    # 直接还原注入点
                    __mode_restore(False)
                if reg[id].get("status") == 0:
                    # 1.可能游戏上一次还原中有异常，但是返回还是正确了 -> 代码方面存在逻辑漏洞
                    raise Exception(f"注册表中存在修改/还原记录，但AOB匹配不上，上一次还原可能有异常。")

            except Exception as e:
                LOG.error(f"aob校验失败，自动修复失败: {e}")
                respond.code = 400
                respond.msg = "aob_code验证失败,并且修复的尝试失败了。"
                return respond

    # 获取进程的内存范围，计入注册表
    if reg[id].get("process_memory_range") is None:
        reg[id]["process_memory_range"] = memory.get_process_memory_range(
            process_id)
    process_memory_range = reg[id]["process_memory_range"]

    if reg[id].get("status") is None:
        reg[id]["status"] = 0  # 0是当前的状态为“还原”
    if reg[id]["status"] == 0:
        # 进入注入模式
        __mode_injection()
    else:
        # 进入还原模式
        __mode_restore()

    # respond.code = 200
    # respond.msg = "success"
    return respond


LOG.debug("game_helper 服务导入初始化完成")
