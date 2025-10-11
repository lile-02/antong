'''
这里定义的并非全是 fastapi 的数据模型
还包含了一些自定义的模型，比如：
自定义报错信息的异常类

错误码：
-1 : 还没定义具体的错误码，先用-1占位

参考资料：

    python原生的异常继承关系：
BaseException
├── Exception
│   ├── ArithmeticError
│   ├── LookupError
│   ├── OSError
│   ├── ... (其他内置异常)
│   └── Warning
│       ├── DeprecationWarning
│       └── ... (其他警告)
├── SystemExit
├── KeyboardInterrupt
└── GeneratorExit
'''

from datetime import datetime


class AppBaseError(Exception):
    '''基础异常基类'''

    def __init__(self, msg, error_code=None):
        self.msg = msg
        self.error_code = error_code
        super().__init__(msg)

    def __str__(self):
        return f"[错误代码 {self.error_code}] {self.msg}" if self.error_code else self.msg

    def get_details(self):
        """获取结构化错误信息
        这里存放的是通用的错误信息，比如错误码、错误信息、时间戳等
        子类直接用 super().get_details()取回的字典，然后update()添加自己的信息即可
        """
        return {
            "error_code": self.error_code,
            "msg": self.msg,
            "timestamp": datetime.now().isoformat()
        }


class AobError(AppBaseError):
    '''Aob校验失败'''

    def __init__(self, msg):
        super().__init__(msg, error_code=-1)

    def get_details(self):
        details = super().get_details()
        return details


class TransParamInitError(AppBaseError):
    '''透传参数初始化失败'''

    def __init__(self, msg):
        super().__init__(msg, error_code=-1)

    def get_details(self):
        details = super().get_details()
        return details


class PtrError(AppBaseError):
    '''指针错误'''

    def __init__(self, msg):
        super().__init__(msg, error_code=-1)

    def get_details(self):
        details = super().get_details()
        return details
