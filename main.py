
import threading

from lib.trainer_pack.pvz import Server
from lib.log import *


if __name__ == '__main__':
    # 启动socket服务
    server = Server()
    
    LOG.info(f"""
          启动socket
          地址:{server.address()}
          超时时间：{server.socket.gettimeout()}
          """)
    
    # 启动监听线程
    listen_thread = threading.Thread(target=server.handle_listen, args=())
    listen_thread.start()