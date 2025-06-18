
from app.utils.log import LOG
import app.utils.memory as memory
import app.utils.injection as injection
import app.utils.compilation as compilation


# 模拟传入的json
killkiss = {
    "id": "LockSun",                       # 唯一标识符
    "process_name": "PlantsVsZombies.exe",  # 进程名
    "bit": "32",                           # 32/64 进程位数
    "address": "0x8af800",                 # 16进制地址/字节数组bytearray 需要支持两种格式
    "injection_code": ["mov dword ptr [edi + 0x5560], 6666",
                       "nop",
                       "nop",
                       "nop"],  # 注入的汇编码，一条指令为一个元素
    "restore_code": ["nop",
                     "nop",]  # （可选）还原码
}

# 预处理
killkiss["address"] = int(killkiss["address"], 16)

if killkiss["bit"] == "32":
    compilation.DEFAULT_MODE = "32"
else:
    compilation.DEFAULT_MODE = "64"

# 编译成机器码
for i in range(len(killkiss["injection_code"])):
    killkiss["injection_code"][i] = compilation.assemble_code(
        killkiss["injection_code"][i])


# 合并机器码
machine_code = ""
for code in killkiss["injection_code"]:
    # 转16进制字符串
    hex_code = "".join([hex(i)[2:].zfill(2) for i in code])
    # 合并
    machine_code += hex_code
killkiss["injection_code"] = machine_code
LOG.debug(killkiss["injection_code"])

process_id = memory.get_process_id(killkiss["process_name"])


# 获取注入点的那条指令，32位 x86 一条指令最长15字节,因此至少读取30字节确保能至少读到2条指令。
raw_machine_code = memory.get_memory_bytes(process_id, killkiss["address"], 30)
# 反汇编
raw_machine_code = compilation.disassemble_code(
    killkiss["address"], raw_machine_code)
LOG.debug(raw_machine_code)

# 获取原命令和jmp命令的长度差异，决定如何填充 nop。
# jmp跳转绝对地址长度为6-7字节
first_command = next(iter(raw_machine_code))
command_count = 1  # 记录读了几条指令

# 汇编获取命令字节长度
first_len = len(compilation.assemble_code(raw_machine_code[first_command]))

diff = 7 - first_len
LOG.debug(f"{raw_machine_code[first_command]} 原长度：{first_len}")
LOG.debug(diff)
total_len = first_len
if diff > 0:
    # jmp长度大于原命令长度，从原命令后一个命令借位置，这两个命令合并为一条
    LOG.debug("jmp长度大于原命令长度，从原命令后一个命令借位置，这两个命令合并为一条")
    # BUG 第二条指令要防止覆盖掉 jmp 等跳走的指令
    next_command = next(iter(raw_machine_code))
    command_count += 1

    next_len = len(compilation.assemble_code(raw_machine_code[next_command]))

    diff = 7 - (first_len + next_len)
    LOG.debug(f"diff: {diff}")

    total_len += next_len
    if diff > 0:
        # 重复执行
        pass

    # BUG 如果没提供原码，则在这里要备份被覆盖的原码，以便还原
    # 从 address 开始，填充 total_len 个 nop
    nop = b"\x90" * total_len
    LOG.debug(f"nop({total_len}): {nop}")
    # BUG 会导致后面的指令解读错误，因为字节码改变了
    injection.injection_code(process_id, killkiss["address"], nop)

else:
    # jmp长度小于原命令长度，直接填充nop
    LOG.debug("jmp长度小于原命令长度，直接填充nop")
    pass

# 申请一块内存空间，存放要注入的机器码
injection_code_len = int(len(killkiss["injection_code"])/2)  # 注入机器码字节长度
LOG.debug(f"注入机器码：{killkiss['injection_code']}注入机器码长度：{injection_code_len}")
# 实际申请长度应该 + 7，因为最后一条指令可能被 jmp 覆盖掉
# 但考虑到jmp回来时可能需要对齐，所以长度应该再多申请8个字节
append_len = injection_code_len + 7 + 8
newmem = memory.allocate_memory(process_id, append_len)
# 新的空间全部用nop填充
injection.injection_code(process_id, newmem[0], b"\x90" * append_len)

# 设置跳转
# 计算偏移
newmem_offset = int(newmem[0], 16) - \
    int(hex(killkiss["address"]), 16)  # 16进制转回10进制
LOG.debug(f"newmem_offset: {hex(newmem_offset)}")

jmp_code = f"jmp {newmem_offset}"
jmp_len = len(compilation.assemble_code(jmp_code))
jmp_back = killkiss['address'] + jmp_len  # 回到原指令地址

LOG.debug(
    f"jmp_code: {jmp_code} ,len {jmp_len}, jmp_back: {hex(jmp_back)},compilation {compilation.assemble_code(jmp_code)}")
injection.injection_code(
    process_id, killkiss["address"], compilation.assemble_code(jmp_code))

# 注入机器码到新申请的内存空间
injection.injection_code(
    process_id, newmem[0], bytes.fromhex(killkiss["injection_code"]))

end_address = int(newmem[0], 16) + injection_code_len
LOG.debug(f"end_address: {hex(end_address)}")

# 在结束位置跳回去
# 确保对齐(8字节对齐)
max_padding = 7  # 最多填充7个字节
while end_address % 8 != 0 and max_padding > 0:
    # 填充一个 90
    injection.injection_code(process_id, end_address, b"\x90")
    end_address += 1
    max_padding -= 1

# 计算偏移
jmp_back_offset = int(hex(jmp_back), 16) - \
    int(hex(end_address), 16)  # 16进制转回10进制
LOG.debug(f"jmp_back_offset: {hex(jmp_back_offset)}")
jmp_back_code = f"jmp {hex(jmp_back_offset)}"
LOG.debug(f"jmp_back_code: {jmp_back_code}")

injection.injection_code(process_id, end_address,
                         compilation.assemble_code(jmp_back_code))

# BUG 因为没做内存回收机制，所以这段空间会一直占用……
