from capstone import CS_ARCH_X86, CS_MODE_32, CS_MODE_64, Cs, CsError
from keystone import Ks, KsError
from keystone import KS_ARCH_X86, KS_MODE_32, KS_MODE_64

try:
    from app.utils.log import LOG
except ModuleNotFoundError:
    from log import LOG
    
LOG.debug("导入编译相关模块")

# 默认使用64位模式
DEFAULT_ARCH = "x86" #KS_ARCH_X86
DEFAULT_MODE = "64" #KS_MODE_64

def assemble_code(assembly, mode=DEFAULT_MODE,arch=DEFAULT_ARCH,Prefix=False):
    '''
    将汇编代码转换为机器码
    
    Args:
        assembly: 汇编代码字符串
        arch: 架构类型，默认为x86
        mode: 模式，默认为32位
        Prefix: 地址大小前缀，默认为False
    
    Returns:
        bytes: 机器码字节
    
    '''
    mode = str(mode)
    if mode == "32":
        mode = KS_MODE_32
    else:
        mode = KS_MODE_64
    
    if arch == "x86":
        arch = KS_ARCH_X86
    else:
        raise ValueError("不支持的架构类型")
    
    LOG.debug(f"汇编代码: {assembly}")
    
    ks = Ks(arch, mode)
    try:
        encoding, count = ks.asm(assembly)
        LOG.debug(f"汇编结果 - encoding: {encoding}, count: {count}")
    except KsError as e:
        LOG.error(f"汇编错误: {e}")
        raise
    
    if not Prefix:
        try:
            if encoding[0] == 0x67:
                # 清除 67 前缀
                encoding = encoding[1:]
        except IndexError as e:
            LOG.error(e)
    return bytes(encoding)

def disassemble_code(base_address,machine_code,mode=DEFAULT_MODE,arch=DEFAULT_ARCH):
    '''
    将机器码反汇编为汇编代码
    
    Args:
        base_address: 反汇编起始地址。这其实是个虚假地址，方便输出看的清楚。
        machine_code: 机器码字节
        arch: 架构类型，默认为x86
        mode: 模式，默认为32位

        
    Returns:
        dict: {"address": "machine code"} 反汇编结果
    '''
    # 确保基址为整数类型
    if not isinstance(base_address, int):
        try:
            base_address = int(base_address,16)
        except (ValueError, TypeError):
            raise TypeError("base_address 必须是整数或16进制字符串")
    
    mode = str(mode)
    if mode == "32":
        mode = CS_MODE_32
    else:
        mode = CS_MODE_64
    
    if arch == "x86":
        arch = CS_ARCH_X86
    else:
        raise ValueError("不支持的架构类型")
    
    md = Cs(arch, mode)
    disassembly = {}
    for insn in md.disasm(machine_code, base_address):
        disassembly[f"0x{insn.address:x}"] = f"{insn.mnemonic} {insn.op_str}"
    return disassembly

def merge_machine_code(code_list):
    '''
    处理代码列表(汇编或机器码)，返回合并后的机器码的16进制表示字符串
    
    Args:
        code_list: 代码列表，可以是汇编或机器码
        
    Returns:
        str: 合并后的机器码的16进制表示字符串(无空格和小写字母)
    '''
    processed_codes = []
    for idx, code in enumerate(code_list):
        LOG.debug(f"处理第{idx+1}条代码: {code}")
        code_type = is_assembly_or_machine_code(code)
        LOG.debug(f"代码类型判断: {code_type}")
        
        if code_type == "assembly":
            try:
                code = assemble_code(code)
                hex_code = "".join([hex(i)[2:].zfill(2) for i in code])
                LOG.debug(f"汇编转换结果: {hex_code}")
            except Exception as e:
                LOG.error(f"汇编转换失败: {e}")
                raise
        else: # 如果是机器码就直接加进去
            # 如果是bytearray格式，则转为bytes格式
            if isinstance(code, bytearray):
                code = bytes(code)
                hex_code = "".join([hex(i)[2:].zfill(2) for i in code])
            else:
                hex_code = code
            LOG.debug(f"机器码直接处理: {hex_code}")
            
        processed_codes.append(hex_code)
    return "".join(processed_codes)

def is_assembly_or_machine_code(code):
    '''
    判断输入代码是汇编代码还是机器码
    
    Args:
        code: 输入的代码，可以是字符串或字节数组
        
    Returns:
        str: "assembly" - 汇编代码
             "machine_code" - 机器码
             "unknown" - 无法确定类型
    '''
    if isinstance(code, (bytes, bytearray)):
        return "machine_code"
    
    if not isinstance(code, str):
        return "unknown"
    
    # 检查是否是机器码（十六进制字符串）
    if all(c in "0123456789abcdefABCDEF " for c in code):
        return "machine_code"
    else:
        return "assembly"
    # 不是机器码就是汇编码
    

if __name__ == "__main__":
    example_memory = bytearray([
        0xB8, 0x01, 0x00, 0x00, 0x00,   # mov eax, 1
        0xC3,                           # ret
        0x55,                           # push ebp
        0x89, 0xE5                      # mov ebp, esp
    ])
    
    try:
        nop_code = assemble_code("nop")
        print(f"nop指令编码结果: {list(nop_code)}")
    except KsError as e:
        print(f"汇编nop指令错误: {e}")
    
    start_addr = 0
    try:
        code = disassemble_code(start_addr, example_memory)
        print(code)
    except CsError as e:
        print(f"反汇编错误: {e}")
    
    # 测试代码类型判断功能
    print(is_assembly_or_machine_code("mov eax, 1"))  # 应该输出 assembly
    print(is_assembly_or_machine_code("B8 01 00 00 00"))  # 应该输出 machine_code
    print(is_assembly_or_machine_code(example_memory))  # 应该输出 machine_code

LOG.debug("正常导入编译模块")