import socket
import time
import json
import traceback
import copy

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
        
        self.pm = Pymem(self.process) # TODO 抽象出一个新的类
        
        self.msg_count = 0
        
        self.index = Index(self)
    
    @property
    @abstractmethod
    def process(self):
        return ""
    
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
                
            # TODO 应该发两个包，一个是数据包的MD5，另一个是数据包
            sent_bytes = client_socket.send(data)
            client_socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            LOG.debug(f"成功发送{sent_bytes}字节数据")
            return True, client_socket
        except (socket.error, ConnectionError) as e:
            LOG.error(f"Error: {str(e)} (类型: {type(e)})")
            # 保存错误堆栈
            LOG.debug(traceback.format_exc()) # TODO 合并方法调用
            return False
        except Exception as e:
            LOG.error(f"Error: {str(e)} (类型: {type(e)})")
            LOG.debug(traceback.format_exc())
            return False

    def send_data(self, data):
        return self.__send_data(data)
    
    def handle_listen(self): # BUG 收到了空消息会导致客户端显示“远程主机关闭了一个现有的连接”
        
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
                # TODO 规范化返回值，见ReadMe.md
                result = self.get_command_filter(decoded_data)
                
                if result:
                    LOG.debug(f"处理结果：{result}".strip("\n"))
                    self.__send_data(result)
                
                # 继续等待下一条消息
                continue
                
            except UnicodeDecodeError as e:
                LOG.error(f"Error: {str(e)} (类型: {type(e)})")
                LOG.debug(traceback.format_exc())
                LOG.debug("Error: 无法解码接收的数据")
                self.__send_data('Error: invalid data format')
            except (ConnectionResetError, ConnectionAbortedError) as e:
                LOG.error(f"Error: {str(e)} (类型: {type(e)})")
                LOG.debug(traceback.format_exc())
                LOG.debug("客户端断开连接，3秒后重试")
                time.sleep(3)
                client_socket = self.wait_for_client()
            except Exception as e:
                LOG.error(f"Error: {str(e)} (类型: {type(e)})")
                LOG.debug(traceback.format_exc())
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
            LOG.error(f"Error reading memory at {hex(address) if isinstance(address, int) else address}: {str(e)}")
            LOG.debug(traceback.format_exc())
            self.__send_data(f"Error: {str(e)} (类型: {type(e)})")
            return None
        
        
            
    def get_command_filter(self,msg):
        if type(msg) == str: 
            return self.get_command_str(msg)
        else:
            LOG.error("msg type is not str")
            return "error: msg type is not str"
    
    def get_command_str(self,msg):
        # 如果不以 / 开头，则不处理
        if not msg.startswith('/'):
            return "not starts with \"/\" \n"
        
        # 优先处理/help和/?
        if msg == "/help" or msg == "/?":
            self.__send_data(self.index.show_command_group())
            return "get help\n"
        
        msg = self.index.check_alias(msg,self.index.to_dict())
        if msg == None:
            return "not found command\n"
        
        # 区分是不是命令组
        if self.index.check_gourp(msg):
            LOG.debug(f"命令组{msg}")
            self.__send_data(self.index.show_command_group(msg))
        else:
            LOG.debug(f"命令{msg}")
            pass
        
                   
        return "get command\n"
    
    #     def __command_help(self):
    #         self.__send_data(f"""             
    # /help - 查看帮助 
    # /server [close/restart] - 服务器控制
    #                                  """)
    #         for i in self.command_dict:
    #             self.__send_data(f"{i} - {self.command_dict[i]['name']} - {self.command_dict[i]['desc']}\n")
                        
    #     def __command_index(self,msg):
    #         if msg in self.command_dict:
    #             LOG.debug(f"执行命令：{msg}")
    #             self.command_dict[msg]["func"]()
    #         else:
    #             self.__send_data(f"未知命令：{msg}。输入 /help 或 /? 查看帮助")
    
    # @property
    # @abstractmethod
    # def command_dict(self):
    #     return {
    #         "":{"name":"","desc":"","func":""},
    #     }
    

class Command:
    '''命令类 用于实例化命令'''
    def __init__(self,
                 alies= [''],         # 命令别名
                 show_name=str(),     # （仅客户端使用）命令外部显示名
                 desc=str(),          # （仅客户端使用）命令描述
                 type="",             # （仅客户端使用）命令关联数据的类型
                 value="",            # （仅客户端使用）命令关联数据的值
                 usage=str(),         # （仅客户端使用）用法
                 example=str(),       # （仅客户端使用）用例
                 func=None):  # （不暴露给客户端）传入函数对象本身
        self.alies =alies
        self.show_name = show_name
        self.desc = desc
        self.type = type
        self.value = value
        self.usage = usage
        self.example = example
        self.func = func
        
    def to_dict(self): 
        alias = []
        if self.alies:
            for i in self.alies:
                alias.append(i)
            alias.pop(0) # 第0个默认为命令的主键
        
        return {
            self.alies[0]:{
                "alias": alias,
                "show_name" : self.show_name,
                "desc" : self.desc,
                "state" : { 
                    "type" : self.type, 
                    "value" : self.value
                },
                "usage": self.usage,
                "example": self.example,
                "func": self.func,
            },
        }
        
    def to_json(self):
        return json.dumps(delete_dict_key(self.to_dict(),"func"))


class Index:
    '''索引类 用于管理命令组'''
    def __init__(self,server = None):
        # self.to_dict = {
        #     "/common_command":{
        #         "alias":["/common"],
        #         "sub":{
        #         }
        #     },
        #     "/game_command":{
        #         "alias":["/game"],
        #         "sub":{
                    
        #         }
        #     }
        # }
        
        self.server = server
        
        self.index_dict = {}
        
        # 初始化命令组
        command_group = [
            self.__CommandGroup("/common_command",["/common"],),
            self.__CommandGroup("/game_command"  ,["/game"]  ,),
        ]
        
        for i in command_group:
            self.index_dict.update(i.to_dict())

        # 添加通用命令
        common_command = [
            Command(['/hello_world','/hw'],"Hello World","Hello,Happy World!",type=int,value=1,usage="/hello_world",example="/hello_world",func=self.__hello_world), # 示例命令
        ]
        
        for i in common_command:
            self.add_command("/common_command",i)
    
    def __hello_world(self):
        self.server.send_data("hello world")
        
    
    def add_command(self,index,command):
        """
        添加命令到索引中
        
        Args:
            index (str): self.index_dict中的key，
            command (Command): 命令实例Command()
        """
        index = self.check_gourp(index)
        if index:
            self.index_dict[index]["sub"].update(command.to_dict())
                
    def show_command_group(self, command_gourp = ""):
        '''
        显示命令组，如果不指定或未知命令组名，则全部显示
        
        Args:
            command_gourp (str): 命令组名，默认为全部
        
        Returns:
            str: json格式的命令组信息
        '''
        
        if command_gourp == "" or self.check_gourp(command_gourp) == None:
            LOG.debug("显示全部命令组")
            LOG.debug(self.to_dict())
            return self.to_json()
        else:
            LOG.debug("显示单个命令组")
            LOG.debug(self.to_dict(command_gourp))
            return self.to_json(command_gourp)
    
    def check_gourp(self,name,callback=(),*args):
        """
        仅检索命令组的别名，返回键名
        如果callback不为空元组，则将键名和*args作为参数传入callback函数。

        Args:
            name (str): 检索的命令组名
            callback (tuple): 回调函数，默认为()
            *args: 回调函数额外参数

        Returns:
            str: （如果不存在则返回None）匹配到的命令组键名
        """
        
        for i in self.index_dict:
            if name == i or name in self.index_dict[i]["alias"]:
                for j in callback: j(i,*args)
                return i
            
        return None
        
    def check_alias(self,name,dict,callback=(),*args):
        """
        检索全部别名，返回键名
        如果callback不为空元组，则将键名和*args作为参数传入callback函数。
        
        Args:
            name(str): 要检索的别名
            dict(dict): 要检索的字典
            callback (tuple): 回调函数，默认为()
            *args: 回调函数额外参数
            
        Returns:
            str: （如果不存在则返回None）匹配到的键名
        """

        for i in dict:
            try:
                if name in dict[i]["alias"]:
                    for j in callback: j(i,*args)
                    return i
                
                elif type(dict[i]) == dict or type(dict[i]) == list:
                    self.check_alias(name,dict[i])
            except:
                pass
            
        return None
    
    def to_dict(self,index=None):
        # 传入索引名，则只返回该索引的字典
        if index and index in self.index_dict:
            return self.index_dict[index] # TODO 要能查找命令，现在只能查找命令组
            
        return self.index_dict
    
    def to_json(self,index=None):
        data = self.to_dict(index)
        # 删除server引用以避免序列化socket对象
        if hasattr(data, '__iter__'):
            for key in list(data.keys()):
                if hasattr(data[key], '__iter__') and 'server' in data[key]:
                    del data[key]['server']
        return json.dumps(delete_dict_key(data, "func"))
    
    class __CommandGroup:
        def __init__(self,name,alias):
            self.name = name
            self.alias = alias
            self.sub = {}
            
        def to_dict(self):
            return {
                self.name:{
                    "alias": self.alias,
                    "sub": self.sub,
                }
            }
    
def is_serializable(obj):
    """检查对象是否可序列化"""
    try:
        json.dumps(obj)
        return True
    except TypeError:
        return False

def preprocess_dict(d):
    """预处理字典，移除不可序列化的对象"""
    if not isinstance(d, dict):
        return d
    
    result = {}
    for k, v in d.items():
        if isinstance(v, dict):
            result[k] = preprocess_dict(v)
        elif isinstance(v, (list, tuple)):
            result[k] = [preprocess_dict(i) if isinstance(i, dict) else i for i in v]
        else:
            if is_serializable(v):
                result[k] = v
    return result

def delete_dict_key(input_dict: dict, key: str, deepcopy=True):
    """
    删除dict中含嵌套dict中的所有key
    返回一个新的dict

    Args:
        input_dict (dict): 要删除key的dict
        key (str): key值
    """
    # 预处理字典，移除不可序列化的对象
    processed_dict = preprocess_dict(input_dict)
    
    if not deepcopy:
        new_dict = processed_dict
    else:
        new_dict = copy.deepcopy(processed_dict)
    
    # 先鉴定dict是否存在key
    if key in new_dict:
        del new_dict[key]
    
    for i in new_dict:
        if type(new_dict[i]) is dict:  # 使用type()检查避免isinstance问题
            new_dict[i] = delete_dict_key(new_dict[i], key, False)
        elif isinstance(new_dict[i], (list, tuple)):  # 正确处理序列类型
            # 处理列表/元组类型
            new_list = []
            for item in new_dict[i]:
                if type(item) is dict:
                    new_list.append(delete_dict_key(item, key, False))
                else:
                    new_list.append(item)
            new_dict[i] = type(new_dict[i])(new_list)  # 保持原始序列类型
    
    return new_dict