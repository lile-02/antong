from fastapi import APIRouter

from app.models.game_helper import *
from app.config import *

from app.utils.log import LOG
import app.utils.memory as memory
import app.utils.injection as injection
import app.utils.compilation as compilation

from pymem import exception

router = APIRouter(prefix="/game_helper", tags=["game_helper"])

@router.post("/memory_changes",response_model=mode_memory_change_respond)
async def memory_change(item: mode_memory_change):
    respond = mode_memory_change_respond(code=422, id=item.id, message="Invalid input")
    
    respond.code = 200
    respond.message = "success"
    return respond


# BUG 程序必须和游戏进程同时启动/同时关闭，否则就会导致逻辑混乱。
# BUG 没做内存回收，反复开关（几百次）会导致内存溢出
@router.post("/injection",response_model=mode_injection_respond)
async def code_injection(item: mode_injection): 
    respond = mode_injection_respond(code=422, id=item.id,msg="Invalid") 
    
    # 注册id
    id = f"{item.process_name}_{item.id}"

    # TODO 代码注入部分抽象进 services
    LOG.debug(f"get item: {item}")
    # 预处理
    ## 处理为10进制地址
    # item.address = int(item.address, 16)
    # LOG.debug (f"item.address.DEC: {item.address}")
    
    ## 区分 32位/64位
    if item.bit == "32":
        compilation.DEFAULT_MODE = "32"
    else:
        compilation.DEFAULT_MODE = "64"
       
    ## 处理注入代码为机器码的16进制表示字符串 
    ## BUG 这个处理的太早了，应该往后一些才处理
    LOG.debug(f"raw item.injection_code: {item.injection_code}")
    item.injection_code = compilation.merge_machine_code(item.injection_code)
    LOG.debug(f"item.injection_code: {item.injection_code}")
    
    ## 取得进程ID
    try:
        process_id = memory.get_process_id(item.process_name)
    except exception.ProcessError as e:
        respond.code = 500
        respond.msg = "game process not found"
        return respond
    
    ## 判断是否拥有 restore_code 字段
    if item.restore_code == None:
        '''
        获取注入点的那条指令，x86 一条指令最长15字节
        因此为确保读取到确保能至少读到n条指令
        至少读取n*15字节
        '''
        ### 第一条指令就是 jmp 的情况
        machine_code = memory.get_memory_bytes(process_id, item.address, 15)
        disassembled_code = compilation.disassemble_code(item.address,machine_code)
        if "jmp" in disassembled_code[item.address]:
            #### 将这条指令用nop替换掉
            machine_code = compilation.merge_machine_code([disassembled_code[item.address]])
            injection.injection_code(process_id, item.address, b"\x90"*int(len(machine_code)/2))

        ### 最多读取一定字节，防止无限循环
        max_bytes = 3000
        start_address = int(item.address, 16)
        item.restore_code = []
        machine_code_array = bytearray()
        flag_found = False
        while max_bytes > 0:
            machine_code = memory.get_memory_bytes(process_id, start_address, 15)
            
            machine_code_array.extend(machine_code)
            
            
            #### 汇编机器码
            disassembled_code = compilation.disassemble_code(int(item.address, 16),machine_code_array)
            
            #LOG.debug(f"disassembled_code: {disassembled_code}")
            
            #### 判断终止
            for i in disassembled_code:
                if "jmp" in disassembled_code[i]:
                    # BUG 如果期间有jne等条件跳转，跳转越过了这个指令，就会导致BUG，这时候要在配置文件里写上还原指令
                    LOG.debug(f"jmp found at {i},{disassembled_code[i]}")
                    flag_found = True
                    
                    ##### 如果 item.end_jmp.address 不存在，则记下 这条 jmp 指令，包含其地址
                    if item.end_jmp.address == "":
                        item.end_jmp.address = i
                        item.end_jmp.code = [disassembled_code[i]]
                        LOG.debug(f"item.end_jmp: {item.end_jmp}")
                        
                    ###### 根据jmp地址裁去machine_code_array 多余的字节
                    tmp_len_jmp = int(len(disassembled_code[i])/2)
                    tmp_offset =int(i, 16)- int(item.address, 16) #+ tmp_len_jmp 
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
        
        ### 如果 restore_code 为空，则说明没有找到 jmp 指令，则直接返回错误
        if len(item.restore_code) == 0:
            respond.code = 400
            respond.msg = "自动寻找结束点失败，没找到jmp指令"
            return respond
        
    else:
        pass
    
    
    
    # 依据注册内容进行注入/还原
    if GAME_HELPER_CHANGE_DICT.get(id) == None or GAME_HELPER_CHANGE_DICT[id]["stauts"] == 0:
        
        ## 注册键
        if GAME_HELPER_CHANGE_DICT.get(id) == None:
            GAME_HELPER_CHANGE_DICT[id] = {
                "injection_address": "0x000000",
                "restore_code": machine_code_array,
                "stauts": 0,
            }   
        
        ## 清理注入点
        ### 获取原始机器码的长度
        raw_machine_code_len = int(len(GAME_HELPER_CHANGE_DICT[id]["restore_code"]))
        # ### 要减去最后一条jmp指令的长度
        # LOG.debug(f"raw_machine_code_len: {raw_machine_code_len}")
        # raw_machine_code_len = raw_machine_code_len - int(len(compilation.merge_machine_code(item.end_jmp.code))/2)
        
        # LOG.debug(f"raw_machine_code_len: {raw_machine_code_len}")
        
        ### 从注入点开始填充 nop 指令
        injection.injection_code(process_id, item.address, b"\x90"*raw_machine_code_len)
        
 
        
        ## 添加 跳回 item.end_jmp 的jmp指令 到注入代码结尾
        if item.end_jmp.address != "":
            ### 编译成机器码（假地址占位）
            tmp_endjmp = compilation.merge_machine_code(["jmp 0x000000"])
            
            ### 添加至注入代码中
            item.injection_code += tmp_endjmp
        else:
            respond.code = 400
            respond.msg = "end_jmp.address 字段不能为空"
            return respond
        
        ## 申请注入代码的内存
        injection_code_len = int(len(item.injection_code)/2)
        LOG.debug(f"injection_code_len: {injection_code_len}")
        injection_mem = memory.allocate_memory(process_id,injection_code_len)
        
        GAME_HELPER_CHANGE_DICT[id]["injection_address"] = injection_mem[0]
        
        ## 清理申请空间
        injection.injection_code(process_id, injection_mem[0], b"\x90"*injection_code_len)
        
        ## 计算偏移地址
        ### 还原item.injection_code 为汇编码
        LOG.debug(f"injection_mem[0] = {injection_mem[0]}, {int(injection_mem[0],16)}")
        tmp_byte_list = [int(item.injection_code[i:i+2], 16) for i in range(0, len(item.injection_code), 2)]
        tmp_bytearray = bytearray(tmp_byte_list)
        
        item.injection_code = compilation.disassemble_code(int(injection_mem[0],16),tmp_bytearray)
        
        
        ## BUG 目前只处理 遇见的第一条 jmp，其他跳转还需额外处理
        # TODO 要与下面那个合并，计算完偏移后直接加到列表里
        tmp_list = []
        flag_first_jmp = False
        for i in item.injection_code:
            if "jmp" in item.injection_code[i] and not flag_first_jmp:
                flag_first_jmp = True
                #### 计算目标地址T
                x1_address = int(item.end_jmp.address,16)
                x2_address = int(i,16)
                LOG.debug(f"x1_address: {x1_address},{hex(x1_address)}; x2_address: {x2_address},{hex(x2_address)}")
                T = x1_address - x2_address
                LOG.debug(f"T: {hex(T)},{T}")
                
                item.injection_code[i] = f"jmp {hex(T)}"
                
                
        ## 再次处理注入代码为机器码的16进制表示字符串 
        
            tmp_list.append(item.injection_code[i])
        item.injection_code = tmp_list
            
        LOG.debug(f"raw item.injection_code: {item.injection_code}")
        item.injection_code = compilation.merge_machine_code(item.injection_code)
        LOG.debug(f"item.injection_code: {item.injection_code}")
        
        ## 注入点设置跳转
        x1_address = int(item.address,16)
        x2_address = int(injection_mem[0],16)
        tmp_offset = x2_address - x1_address
        tmp_jmp = f"jmp {tmp_offset}"
        tmp_jmp = compilation.merge_machine_code([tmp_jmp])
        
        injection.injection_code(process_id,item.address,bytes.fromhex(tmp_jmp))
        
        ## 注入代码
        injection.injection_code(process_id, injection_mem[0], bytes.fromhex(item.injection_code))

        ## 修改注册状态
        GAME_HELPER_CHANGE_DICT[id]["stauts"] = 1
        
        respond.code = 200
        respond.msg = "success"
        respond.state = True if GAME_HELPER_CHANGE_DICT[id]["stauts"] == 1 else False
        return respond
    else:
        ## 不是注入状态就还原
        LOG.debug(f"restore injection: {GAME_HELPER_CHANGE_DICT[id]}")
        LOG.debug(f"restore_code:{GAME_HELPER_CHANGE_DICT[id]['restore_code']}")
        injection.injection_code(process_id, item.address, bytes(GAME_HELPER_CHANGE_DICT[id]["restore_code"]))
        GAME_HELPER_CHANGE_DICT[id]["stauts"] = 0
        respond.code = 200
        respond.msg = "success"
        respond.state = False if GAME_HELPER_CHANGE_DICT[id]["stauts"] == 0 else True
        return respond
    

