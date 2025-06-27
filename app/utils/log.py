
import logging
import os
import time


class Log:
    def __init__(self, log_path, log_name="root", level="DEBUG"):

        logging.basicConfig(filename=log_path,
                            filemode='a',
                            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                            datefmt='%Y-%m-%d %H:%M:%S',
                            level=level,
                            encoding='utf-8')

        self.logger = logging.getLogger(log_name)

        if log_name == "root":
            self.info("主日志服务启动")
        else:
            self.info(f"{log_name}日志服务启动")

    def debug(self, msg):
        print(self.logger.name+" DEBUG "+str(msg))
        self.logger.debug(msg)

    def info(self, msg):
        print(self.logger.name+" INFO "+str(msg))
        self.logger.info(msg)

    def warning(self, msg):
        print(self.logger.name+" WARNING "+str(msg))
        self.logger.warning(msg)

    def error(self, msg):
        print(self.logger.name+" ERROR " + str(msg))
        self.logger.error(msg)

    def fatal(self, msg):
        print(self.logger.name+" FATAL " + str(msg))
        self.logger.fatal(msg)


time_now = time.strftime("%Y-%m-%d-%H-%M-%S", time.localtime())
os.makedirs("./log", exist_ok=True)
LOG_PATH = f"./log/{time_now}.log"
LOG = Log(LOG_PATH)
del time_now
LOG.debug("日志模块正常导入")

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
