
import logging,os,time


class Log:
    def __init__(self, log_path, log_name="root",level="DEBUG"):
        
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
        print("==DEBUG==")
        print(msg)
        self.logger.debug(msg)
        
    def info(self, msg):
        print("==INFO==")
        print(msg)
        self.logger.info(msg)
        
    def warning(self, msg):
        print("==WARNING==")
        print(msg)
        self.logger.warning(msg)
        
    def error(self, msg):
        print("==ERROR==")
        print(msg)
        self.logger.error(msg)
        
    def fatal(self, msg):
        print("==FATAL==")
        print(msg)
        self.logger.fatal(msg)

time_now = time.strftime("%Y-%m-%d-%H-%M-%S", time.localtime())
os.makedirs("./log", exist_ok=True)
LOG_PATH = f"./log/{time_now}.log"
LOG = Log(LOG_PATH)
del time_now

if __name__ == "__main__":
    import time
    time_now = time.strftime("%Y-%m-%d-%H-%M-%S", time.localtime())
    os.makedirs("./log", exist_ok=True)
    log_path = f"./log/{time_now}.log"
    LOG = Log(log_path)
    # 子日志写法
    LOG_son = Log(log_path,"son")

    