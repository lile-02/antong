from pydantic import BaseModel

class mode_memory_revise(BaseModel): # 内存修改
    id: str          # （组内）唯一标识符
    process_name:str # 进程名，同一个进程会被认为是同一组
    address:str      # 16进制地址
    value:str        # 新的值
    

class mode_injection(BaseModel): # 注入/还原
    id: str                               # （组内）唯一标识符
    process_name: str                     # 进程名，同一个进程会被认为是同一组
    bit: str                              # 注入的位数
    address: str                          # 16进制地址/字节数组
    injection_code: list[str]             # 注入的汇编码或机器码，一条指令为一个元素
    restore_code: list[str] | None = None # （可选）还原的汇编码或机器码，一条指令为一个元素
    
    
