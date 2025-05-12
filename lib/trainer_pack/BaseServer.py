import socket
import time
import json

from pymem import Pymem
from abc import ABC,abstractmethod

from lib.log import *
from lib.global_var import *

class BaseServer(ABC):
    def __init__(self):
        self.server_ip = '127.0.0.1'
        self.server_port = 8906
        self.socket = socket.socket()
        
        self.socket.bind((self.server_ip, self.server_port))
        self.socket.listen(5) # 最大监听连接数
        self.socket.settimeout(5) # 设置超时时间
        
        self.client_socket = [] # 默认只对0号处理，当0号失效时删除0号
        
        self.pm = Pymem(self.process)
        
        self.msg_count = 0
    
    def address(self):
        return f"{self.server_ip}:{self.server_port}"
    
    def wait_for_client(self):
        count = 0
        while True:
            count += 1
            LOG.debug("等待客户端连接...")
            try:
                conn, address = self.socket.accept()
                LOG.debug(f"客户端{address}已连接")
                break
            except socket.timeout:
                LOG.debug(f"等待超时,第{count}次")
                continue
            
        try:
            self.client_socket.pop(0)
        except IndexError:
            pass
        self.client_socket.append(conn)

        return self.client_socket[0]
    
    def __msg_count_reset(self):
        self.__send_data(f"服务端共发送 {self.msg_count + 1} 条数据(含此条)")
        LOG.debug(self.msg_count)
        self.msg_count = 0
    
    def __send_data(self, data):
        """发送数据，使用现有连接或创建新连接"""
        
        if isinstance(data, dict):
            # 处理JSON数据
            LOG.debug(f"发送JSON数据（dict）：{data}")
            data = json.dumps(data)
            if not data.endswith("\r\n"):
                data += "\r\n"
            data = data.encode('utf-8')
        else:
            # 处理普通字符串数据
            LOG.debug(f"发送字符串数据（str）：{data}")
            if not data.endswith("\r\n"):
                data += "\r\n"
            if not isinstance(data, bytes):
                data = str(data).encode('utf-8')
        
        self.msg_count += 1
        try:
            client_socket = self.client_socket[0]
                
            sent_bytes = client_socket.send(data)
            client_socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            LOG.debug(f"成功发送{sent_bytes}字节数据")
            return True, client_socket
        except (socket.error, ConnectionError) as e:
            LOG.debug(f"Error: {str(e)} (类型: {type(e)})")
            LOG.debug(f"发送失败: {str(e)}")
            return False
        except Exception as e:
            LOG.debug(f"Error: {str(e)} (类型: {type(e)})")
            return False

    def send_data(self, data):
        return self.__send_data(data)
    
    def handle_listen(self):
        
        client_socket = self.wait_for_client()
        
        while True:
            try:
                data = client_socket.recv(1024)
                if not data:  # 客户端断开连接
                    LOG.debug("客户端断开连接，3秒后重试")
                    time.sleep(3)
                    client_socket = self.wait_for_client()
                    continue
                    
                decoded_data = data.decode('utf-8').strip()
                LOG.debug(f"接收到数据：{decoded_data}")
                
                # 保持连接状态
                success, client_socket = self.__send_data(f"server received:{decoded_data}\n")
                result = self.get_command_filter(decoded_data)
                
                if result:
                    LOG.debug(f"处理结果：{result}".strip("\n"))
                    self.__send_data(result)
                
                # 继续等待下一条消息
                continue
                
            except UnicodeDecodeError as e:
                LOG.debug(f"Error: {str(e)} (类型: {type(e)})")
                LOG.debug("Error: 无法解码接收的数据")
                self.__send_data('Error: invalid data format')
            except (ConnectionResetError, ConnectionAbortedError) as e:
                LOG.debug(f"Error: {str(e)} (类型: {type(e)})")
                LOG.debug("客户端断开连接，3秒后重试")
                time.sleep(3)
                client_socket = self.wait_for_client()
            except Exception as e:
                LOG.debug(f"Error: {str(e)} (类型: {type(e)})")
                LOG.debug("3秒后尝试重新连接……")
                time.sleep(3)
                client_socket = self.wait_for_client()
            
            finally:
                LOG.debug("处理完成，等待下一条消息")
                self.__msg_count_reset()
            
    def get_process_base_address(self,number_system="hex"):
        """获取基址"""
        match number_system.lower():
            case "bin":
                return bin(self.pm.process_base.lpBaseOfDll)
            case "oct":
                return oct(self.pm.process_base.lpBaseOfDll)
            case "dec":
                return self.pm.process_base.lpBaseOfDll
            case "hex":
                return hex(self.pm.process_base.lpBaseOfDll)
            case _:
                raise ValueError(f"Unsupported number system: {number_system}")
    
    def get_address_value(self, address, type="int"):
        '''获取内存地址的值，支持多种数据类型'''
        try:
            # 验证和转换地址参数
            if isinstance(address, str):
                if not address.startswith('0x'):
                    try:
                        address = int(address, 16)
                    except ValueError:
                        raise ValueError(f"Invalid hex string: {address}")
            elif isinstance(address, int):
                if address < 0:
                    raise ValueError(f"Address cannot be negative: {address}")
            else:
                raise TypeError(f"Unsupported address type: {type(address)}")

            # 执行内存读取操作
            match type.lower():
                case "int":
                    return self.pm.read_int(address)
                case "float":
                    return self.pm.read_float(address)
                case "double":
                    return self.pm.read_double(address)
                case "short":
                    return self.pm.read_short(address)
                case "long":
                    return self.pm.read_long(address)
                case "string":
                    return self.pm.read_string(address)
                case _:
                    raise ValueError(f"Unsupported data type: {type}")
                    
        except Exception as e:
            LOG.debug(f"Error reading memory at {hex(address) if isinstance(address, int) else address}: {str(e)}")
            self.__send_data(f"Error: {str(e)} (类型: {type(e)})")
            return None
        
        
            
    def get_command_filter(self,msg):
        if type(msg) == str: 
            return self.get_command_str(msg)
    
    def get_command_str(self,msg):
        # 如果不以 / 开头，则不处理
        if not msg.startswith('/'):
            return "not starts with \"/\" \n"
        
        match msg:
            case "/help":
                self.__command_help()
            case "/?":
                self.__command_help()
            
            case "/server close":
                self.socket.close()
                LOG.debug("服务器关闭")
                
            case "/server restart":
                self.socket.close()
                LOG.debug("服务器重启")
                self.__init__()
                
            case _:
                self.__command_index(msg)
                   
        return "get command\n"
    
    def __command_help(self):
        self.__send_data(f"""             
/help - 查看帮助 
/server [close/restart] - 服务器控制
                                 """)
        for i in self.command_dict:
            self.__send_data(f"{i} - {self.command_dict[i]['name']} - {self.command_dict[i]['desc']}\n")
                    
    def __command_index(self,msg):
        if msg in self.command_dict:
            LOG.debug(f"执行命令：{msg}")
            self.command_dict[msg]["func"]()
        else:
            self.__send_data(f"未知命令：{msg}。输入 /help 或 /? 查看帮助")
    
    @property
    @abstractmethod
    def command_dict(self):
        return {
            "":{"name":"","desc":"","func":""},
        }
        
    @property
    @abstractmethod
    def process(self):
        return ""

class Command:
    def __init__(self):
        pass