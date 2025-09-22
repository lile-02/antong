'''
INFO 这个模块必需用 import config 导入
这是因为 Python 的模块缓存机制导致的。
例如
如果其他模块通过 from app.core.config import LAST_TRANS_PARAM 导入变量，后续对 config.py 中 LAST_TRANS_PARAM 的修改不会自动同步到已导入的变量
↑重点在于【修改】，如果只读，则可以用 from
'''

DEBUG = True

# BUG 其他使用透传参数的会修改这个变量，因此导致我没办法“初始化”，必须重新请求透传参数
# 因此，需要新增一个
TRANS_PARAM_RAW: dict = {}  # 原始的收到的透传参数
# 将上面那个挪到下面那个，这样需要初始化的时候，旧重新覆写一次就好了。
TRANS_PARAM: dict = {}
'''收到的透传参数'''

LAST_TRANS_PARAM: dict = {}
'''
上一次收到的透传参数,实际并不是dict 而是TransParam对象，但是这个对象实现了dict相关的方法，因此可以直接用dict的语法操作
'''

MSG_BOT_WEBHOOK_LOW_PRIORITY = 'https://open.feishu.cn/open-apis/bot/v2/hook/e7165c4e-35d2-4e6c-a630-1f37c4403610'
MSG_BOT_WEBHOOK_HIGH_PRIORITY = 'https://open.feishu.cn/open-apis/bot/v2/hook/e42438bf-85c5-4b1d-a3e5-2ccdcb318d3e'

AOB_WILDCARD = ["??", "S1", "S2", "S3",
                "S4", "S5", "S6", "S7",
                "S8", "S9", "S0"]


GAME_CUTTER_RUNNING = False
'''
游戏切片状态标记位
'''

GAME_CUTTER_INTERRUPT = False
'''
游戏切片强制中断标记位
'''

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
