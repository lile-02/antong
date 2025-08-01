from app.utils import type_analysis
from app.utils.log import LOG, log_decorator
from app.models.game_helper import *

import app.utils.memory as memory
import app.utils.injection as injection
import app.utils.compilation as compilation

from app.config import *

LOG.debug("game_helper 服务导入初始化")


@log_decorator(__name__)
def __item_lower(item: ModeInjection):
    for i in range(len(item.injection_code)):
        try:
            item.injection_code[i] = item.injection_code[i].lower()
        except:
            pass

# BUG 如果失败了不应该记录缓存


@log_decorator(__name__)
def code_injection(process_id: int, modifier: ModeInjection, respond: GamehelperRespond, bit_64: bool) -> GamehelperRespond:
    """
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
                respond.code = 400
                respond.msg = "ModuleName未找到"
                return respond

            # 预留添加跳转回来的代码，以便正确预估注入代码的长度
            modifier.injection_code.append("jmp 00000000")
            injection_code_len = len(compilation.merge_machine_code(
                modifier.injection_code))

            # 申请内存空间，如果申请失败就往前步进重新申请
            memory_step = 1024 * 1024  # 步长为1MB
            count = 0  # 尝试次数
            max_count = 128  # 最大尝试次数
            while reg.get("allocation_address") is None and count < max_count:
                count += 1
                target_address += memory_step  # 不断往前步进
                reg["allocation_address"] = memory.allocate_memory_near(
                    process_id,
                    target_address,
                    injection_code_len)
            if max_count == count:
                LOG.error(f"达到最大步长，申请内存空间失败")
                respond.code = 400
                respond.msg = "达到最大步长，申请内存空间失败"
                return respond
            allocation_address = reg["allocation_address"]

            # 重写跳转指令
            modifier.injection_code[-1] = f"jmp {injection_point + 5}"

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
        modifier.restore_code = compilation.merge_machine_code(
            modifier.restore_code)

        x = len(modifier.restore_code)-len(jump_code)  # 长度差值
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
        modifier.restore_code = compilation.merge_machine_code(
            modifier.restore_code)
        # 注入代码
        injection.injection_code(
            process_id,
            injection_point,
            modifier.restore_code)

        reg["status"] = 0
        if should_respond:
            respond.code = 200
            respond.msg = "success"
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
    __item_lower(modifier)

    # 取回注册信息
    reg = modifier.reg

    # # 取得进程id
    # if reg.get("process_id") is None:
    #     try:
    #         reg["process_id"] = memory.get_process_id(
    #             modifier.process_name)  # BUG 不存在此字段
    #     except Exception as e:
    #         LOG.error(f"游戏进程未找到: {e}")
    #         respond.code = 500
    #         respond.msg = "游戏进程未找到"
    #         return respond
    # process_id = reg["process_id"]

    # 处理注入点，记录在注册id里
    # 如果不存在address的记录，则尝试寻找 # PERF 可以把后面扫描全部模块的操作放在此之前，这里就不用扫了。

    # 获取进程的内存范围，计入注册表
    if reg.get("process_memory_range") is None:
        reg["process_memory_range"] = memory.get_process_memory_range(
            process_id)
    process_memory_range = reg["process_memory_range"]

    if reg.get("injection_point") is None:  # PERF 通过上面已经扫的地址计算偏移
        reg["injection_point"] = memory.get_module_base_address(
            process_id, modifier.module) + int(modifier.offset, 16)
    injection_point = reg["injection_point"]

    # 根据aob_code验证注入点是否正确
    # 需要验证aob_code的情况
    # - 第一次注入前
    # - 现在是还原状态
    check_need_aob_code = reg.get(
        "status") is None or reg.get("status") == 0
    if modifier.aob_code != None and check_need_aob_code:
        modifier.aob_code = type_analysis.bytearray_check(modifier.aob_code)
        # 获取aob_code 的长度
        aob_code_len = len(modifier.aob_code)
        # 从注入点开始读取aob_code_len个字节
        check_code = memory.get_memory_bytes(
            process_id, injection_point, aob_code_len)
        # 验证aob_code是否正确
        if check_code != modifier.aob_code:
            LOG.warning(
                f"aob_code验证失败，注入点: {injection_point}, aob_code: {modifier.aob_code}, check_code: {check_code}")
            LOG.warning(f"尝试自动修复")
            try:
                is_fixed = True
                if reg.get("status") is None:
                    # 这可能是游戏被注入过，然后程序崩溃被重新拉起来了，导致注册表记录丢失。
                    # 直接还原注入点
                    fix_msg = "尝试还原注入点修复"
                    __mode_restore(False)
                elif reg.get("status") == 0:
                    # 1.可能游戏上一次还原中有异常，但是返回还是正确了 -> 代码方面存在逻辑漏洞
                    raise Exception(f"注册表中存在修改/还原记录，但AOB匹配不上，上一次还原可能有异常。")

                # 再次检查aob_code是否正确
                check_code = memory.get_memory_bytes(
                    process_id, injection_point, aob_code_len)
                if check_code != modifier.aob_code:
                    raise Exception(f"尝试修复方式 {fix_msg} 后，aob_code验证失败")

            except Exception as e:
                LOG.error(f"aob校验失败，自动修复失败: {e}")
                respond.code = 400
                respond.msg = "aob_code验证失败,并且修复的尝试失败了。"
                return respond
        else:
            is_fixed = False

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
def memory_modify(modifier: ModeMemoryOperation, respond: GamehelperRespond):
    '''
    修改内存数据

    Args:
        process_id (int): 进程id
        base_address Union[str, int]: 内存基地址
        offset (list): 偏移量列表，依次偏移
        new_data: 新数据

    Returns:
        None

    '''


LOG.debug("game_helper 服务导入初始化完成")
