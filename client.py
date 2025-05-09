



from email import message
import socket
import time
import threading
import queue

class Client:
    def __init__(self, ip, port):
        self.ip = ip
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((self.ip, self.port))
        
        self.message_queue = queue.Queue()
        self.receive_thread = None
        self.running = False
        self._start_receiver()
        
    def _start_receiver(self):
        """启动消息接收线程"""
        self.running = True
        self.receive_thread = threading.Thread(target=self._receive_loop)
        self.receive_thread.daemon = True
        self.receive_thread.start()

    def _receive_loop(self):
        """接收消息的线程函数"""
        buffer = ""
        while self.running:
            try:
                data = self.sock.recv(4096)
                if not data:
                    print("服务器断开连接")
                    self.running = False
                    break
                    
                buffer += data.decode()
                
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    if line:
                        self.message_queue.put(line)
                        
            except (ConnectionError, OSError) as e:
                print(f"接收错误: {str(e)}")
                self.running = False
                break
            except Exception as e:
                print(f"意外错误: {str(e)}")
                self.running = False
                break

    # def clear_buffer(self):
    #     """清理缓存区"""
    #     while not self.message_queue.empty():
    #         self.message_queue.get()

    def send_message(self, message):
        try:
            self.sock.sendall((message + '\n').encode())
        except (ConnectionError, OSError) as e:
            print(f"发送错误: {str(e)}")
            self.running = False
            raise
    
    def receive_message(self):
        """获取接收到的消息"""
        try:
            return self.message_queue.get_nowait()
        except queue.Empty:
            return None
    
    def close(self):
        self.running = False
        if self.receive_thread and self.receive_thread.is_alive():
            self.receive_thread.join(timeout=1)
        self.sock.close()
        self.message_queue = queue.Queue()

def link_to_server():
    try:
        client.close()
    except:
        pass
    
    while True:
        try:
            client = Client('127.0.0.1', 8906)
            return client
        except (ConnectionRefusedError, socket.timeout) as e:
            print(f"连接失败({str(e)})，3秒后重试...")
            time.sleep(3)
        except Exception as e:
            print(f"意外错误({str(e)})，3秒后重试...")
            time.sleep(3)

        
if __name__ == '__main__':
    client = link_to_server()
    
    while True:
        message = input('Enter message: ').strip()
        if message == 'exit':
            break
        
        try:
            client.send_message(message)

            time.sleep(0.2)  # 等待服务器响应
            
            count = 0
            while not client.message_queue.empty():
                received = client.receive_message()
                print(f"[服务器响应] {received}")
                count += 1
                
            if count == 0:
                print("服务器无响应")
                client = link_to_server()
            else:
                print(f"共收到{count}条消息")

        except (ConnectionAbortedError, ConnectionResetError):
            print("服务器已断开连接，自动重连")
            client = link_to_server()
    
    client.close()
    exit()