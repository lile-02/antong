
import logging
import os
from pathlib import Path
import time
import sys
import traceback

from lib.base_serv import msg_bot

import app.Core.core.config as config

from datetime import datetime


class Log:
    def __init__(self, log_name="root"):
        self._has_console = hasattr(
            sys.stdout, 'isatty') and sys.stdout.isatty()

        self.logger = logging.getLogger(log_name)

        if log_name == "root":
            self.info("主日志服务启动")
        else:
            self.info(f"{log_name}日志服务启动")

    def __build_head(self):
        if config.LAST_TRANS_PARAM.get("token"):  # 存在token字段
            token = config.LAST_TRANS_PARAM["token"]
        else:
            token = "emptyToken"

        now = datetime.now()
        milliseconds = now.microsecond // 1000
        formatted_time = now.strftime(
            "%Y-%m-%d %H:%M:%S") + f",{milliseconds:03d}"

        head = f" - {config.PROGRAME_VERSION} - {formatted_time} - {self.logger.name} - {token} -"
        return head

    # BUG self.logger.name实际取到的东西有时候不正确
    # 并非期望的当前调用该函数所在的模块名，而是这个函数原本所在的模块名
    # TODO 另外报错的时候需要具体到哪一行报错，现在只会提示哪个函数报错
    def debug(self, msg, exc_info=False):
        if self._has_console:
            print(self.__build_head() + " DEBUG " + str(msg))  # 这个是给开发者看的
        self.logger.debug(msg=msg, exc_info=exc_info)

    def info(self, msg, exc_info=False):
        if self._has_console:
            print(self.__build_head() + " INFO " + str(msg))  # 这个是对外交流用的
        self.logger.info(msg, exc_info=exc_info)

    def warning(self, msg, exc_info=False):  # 这个级别只是单纯的警告，比如不规范的输入之类的，通常程序有做自动修复。
        if self._has_console:
            print(self.__build_head() + " WARNING " + str(msg))
        self.logger.warning(msg, exc_info=exc_info)
        # msg_bot.send_msg(self.logger.name+" WARNING " +
        # str(msg)+"\n"+traceback.format_exc())

    def error(self, msg, exc_info=False):  # 这个级别是服务级的，即单个服务遇到了异常。
        if self._has_console:
            print(self.__build_head()+" ERROR " + str(msg))
        self.logger.error(msg, exc_info=exc_info)
        msg_bot.send_msg(self.__build_head() + " ERROR " +
                         str(msg)+"\n"+traceback.format_exc())

    def fatal(self, msg, exc_info=False):  # 这个级别是程序级的，即遇到了影响整个程序的错误。
        if self._has_console:
            print(self.__build_head()+" FATAL " + str(msg))
        self.logger.fatal(msg, exc_info=exc_info)
        msg_bot.send_msg_priority(self.__build_head() + " FATAL " +
                                  str(msg)+"\n"+traceback.format_exc())


class UvicornErrorLogger(logging.Handler):
    def emit(self, record):
        if "Exception in ASGI application" in record.getMessage():
            msg_bot.send_msg_priority(
                f"{record.getMessage()}\n{traceback.format_exc()}")

        # 默认继续处理日志
        super().emit(record)


time_now = time.strftime("%Y-%m-%d-%H-%M-%S", time.localtime())

if getattr(sys, 'frozen', False):
    log_dir = os.path.dirname(sys.executable)
else:
    log_dir = Path(__file__).parent.parent.parent

log_dir = os.path.join(log_dir, "log")
os.makedirs(log_dir, exist_ok=True)
LOG_PATH = os.path.join(log_dir, f"{time_now}.log")
LOG_LEVEL = "DEBUG"  # BUG 这里应该是程序启动参数指定的日志等级，而不是写死的
logging.basicConfig(filename=LOG_PATH,
                    filemode='a',
                    format='%(asctime)s.%(msecs)03d - %(name)s - %(levelname)s - %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S',
                    level=LOG_LEVEL,
                    encoding='utf-8')
LOG = Log()

# 捕获uvicorn日志记录器
UVICORN_LOGGER = logging.getLogger("uvicorn.error")
UVICORN_LOGGER.addHandler(UvicornErrorLogger())

del time_now, log_dir

LOG.debug(f'''客服丰川祥子很不高兴为您服务。
         日志路径：{LOG_PATH}
         日志等级：{LOG_LEVEL}
         
         程序版本：{config.PROGRAME_VERSION}
         ''')
LOG.debug("日志模块正常导入")

# TODO 实现fastapi的全局异常捕获


def log_decorator(module_name):
    """通用日志装饰器

    Args:
        module_name (str): 模块名称，用于日志记录器命名

    Returns:
        function: 装饰器函数
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            LOG.logger.name = f"{module_name}."
            LOG.debug(f"[invoke] 调用 {func.__name__}({args}, {kwargs}) 函数")
            result = func(*args, **kwargs)
            if result is not None:
                LOG.debug(f"[/invoke] {func.__name__} 函数返回: {result}")
            else:
                LOG.debug(f"[/invoke] {func.__name__} 函数没有返回值")
            return result
        return wrapper
    return decorator
