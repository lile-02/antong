
from lib.trainer_pack.BaseServer import *

class Server(BaseServer):
    def __init__(self):
        super().__init__()
        
        LOG.debug("载入服务 pvz")
        
    @property
    def command_dict(self):
        return {
            "/sun_add":{"name":"加 X 阳光","desc":"sun_add X","func":self.sun_add},
        }
    
    @property
    def process(self):
        return "PlantsVsZombies.exe"
        
    def sun_add(self, num = 100):
        address = self.get_process_base_address()
        
        # 计算偏移地址
        ## 偏移地址
        offset_list = [0x6BC410, 0,0x768,0x5560]
        for i in range(len(offset_list)-1):
            try:
                address = int(address,16)
            except:
                pass
            address = self.get_address_value( address + offset_list[i])
        address = address + offset_list[-1]
        
        value = self.get_address_value(address)
        self.send_data(f"当前阳光值：{value}")
        
        value += num
        
        # 写入数据
        self.pm.write_int(address, value)
        check_value = self.get_address_value(address)
        self.send_data(f"增加阳光后：{check_value}")
        
            