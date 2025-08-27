
DEBUG = True

TRANS_PARAM: dict = {}  # 收到的透传参数
LAST_TRANS_PARAM: dict = {}  # 上一次收到的透传参数

MSG_BOT_WEBHOOK_LOW_PRIORITY = 'https://open.feishu.cn/open-apis/bot/v2/hook/e7165c4e-35d2-4e6c-a630-1f37c4403610'
MSG_BOT_WEBHOOK_HIGH_PRIORITY = 'https://open.feishu.cn/open-apis/bot/v2/hook/e42438bf-85c5-4b1d-a3e5-2ccdcb318d3e'

# GAME_HELPER_CHANGE_DICT = {}
'''
"process_name+id": { # 进程名+注入id组成的唯一标识
    "injection_address": "0x000000", # 注入点jmp的注入代码地址
    "restore_code": "00000000", # 恢复码，用于恢复原有代码
    "stauts": Bool # 注入状态，0表示未注入，1表示已注入
    # 32 位程序的寄存器
    "register_32": {
        "eax": "0x0",
        "ebx": "0x0",
        "ecx": "0x0",
        "edx": "0x0",
        "esi": "0x0",
        "edi": "0x0",
        "esp": "0x0",
        "ebp": "0x0"
    }
    # 64 位程序的寄存器
    "register_64": {
        "rax": "0x0",
        "rbx": "0x0",
        "rcx": "0x0",
        "rdx": "0x0",
        "rsi": "0x0",
        "rdi": "0x0",
        "rsp": "0x0",
        "rbp": "0x0",
        "r8": "0x0",
        ...
        "r15": "0x0"
    }

}

'''
