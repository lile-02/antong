
import logging
import os
import time
import sys


class Log:
    def __init__(self, log_name="root"):
        self._has_console = hasattr(sys.stdout, 'isatty') and sys.stdout.isatty()

        self.logger = logging.getLogger(log_name)

        if log_name == "root":
            self.info("主日志服务启动")
        else:
            self.info(f"{log_name}日志服务启动")

    def debug(self, msg, exc_info=False):
        if self._has_console:
            print(self.logger.name+" DEBUG "+str(msg))
        self.logger.debug(msg, exc_info=exc_info)

    def info(self, msg, exc_info=False):
        if self._has_console:
            print(self.logger.name+" INFO "+str(msg))
        self.logger.info(msg, exc_info=exc_info)

    def warning(self, msg, exc_info=False):
        if self._has_console:
            print(self.logger.name+" WARNING "+str(msg))
        self.logger.warning(msg, exc_info=exc_info)

    def error(self, msg, exc_info=False):
        if self._has_console:
            print(self.logger.name+" ERROR " + str(msg))
        self.logger.error(msg, exc_info=exc_info)

    def fatal(self, msg, exc_info=False):
        if self._has_console:
            print(self.logger.name+" FATAL " + str(msg))
        self.logger.fatal(msg, exc_info=exc_info)


time_now = time.strftime("%Y-%m-%d-%H-%M-%S", time.localtime())
os.makedirs("./log", exist_ok=True)
LOG_PATH = f"./log/{time_now}.log"
LOG_LEVEL = "DEBUG"
logging.basicConfig(filename=LOG_PATH,
                    filemode='a',
                    format='%(asctime)s.%(msecs)03d - %(name)s - %(levelname)s - %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S',
                    level=LOG_LEVEL,
                    encoding='utf-8')
LOG = Log()
del time_now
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


if __name__ == "__main__":
    import time
    time_now = time.strftime("%Y-%m-%d-%H-%M-%S", time.localtime())
    os.makedirs("./log", exist_ok=True)
    log_path = f"./log/{time_now}.log"
    LOG = Log(log_path)
    LOG.info("日志测试")
    # 子日志写法
    LOG_son = Log(log_path, "son")
    LOG_son.info("子日志测试")
