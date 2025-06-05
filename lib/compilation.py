from re import L
from capstone import CS_ARCH_X86, CS_MODE_32, CS_MODE_64, Cs, CsError
from keystone import Ks, KsError
from keystone import KS_ARCH_X86, KS_MODE_32, KS_MODE_64

# 默认使用64位模式
DEFAULT_ARCH = "x86" #KS_ARCH_X86
DEFAULT_MODE = "64" #KS_MODE_64
try:
    from lib.log import LOG
except ModuleNotFoundError:
    from log import LOG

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
    
    ks = Ks(arch, mode)
    encoding, count = ks.asm(assembly)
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
