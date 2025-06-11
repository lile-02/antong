
DEBUG = True

GAME_HELPER_CHANGE_DICT = {}
'''
"process_name+id": { # 进程名+注入id组成的唯一标识
    "injection_address": "0x000000", # 注入点jmp的注入代码地址
    "restore_code": "00000000", # 恢复码，用于恢复原有代码
    "stauts": Bool # 注入状态，0表示未注入，1表示已注入
}

'''