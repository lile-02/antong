
# 时序
1. 
表示层：等待游戏拉起 -> 修改器可用（按键由灰转亮）
服务层Agent：从数据层获取修改项


X.（注入完成）
服务层Server：将现在的状态（注入/还原）-> Agent -> 表示层修改状态

# 表示层（客户端）

# 数据层（后台）
## 数据结构
**应当至少保证存储以下字段**
```json
{
    "process_name":"str",     # 进程名 # 这个进程应该和游戏配置里的监听进程联动 # 不能锁死，因为有些游戏监听进程和实际进程不一致
    "version": "str",         # 版本号 # 用 进程+版本 就能代表一个 组 # 这个版本号应该和游戏配置里联动
    "bit":"str",              # 32/64 进程位数 # 在后台这边应该显示为类似bool的结构
    "modifications": { # 基于代码注入的修改项（实现复杂功能，例如无限跳、十倍经验等）
        "mod_"+"str":{,#这个key是修改项（单个游戏中的）中唯一标识符
            "name": str, # 前端显示名称
            "desc": str,  # 前端显示描述
            "allow": bool, # 修改是否有效
            "override_mode": bool, # 覆盖模式
            "address": "str",              # 16进制地址/字节数组bytearray 需要支持两种格式
            "injection_code": ["str",...], # 注入的汇编码，一条指令为一个元素
            "restore_code": ["str",...],    # （可选）还原码
            "aob_code":"str",               # （可选）aob特征码，用于定位注入位置，如果游戏版本更新了，用这个特征码可以定位到新的注入点。
        },
        ...
    },
    "memory_changes": { # 基于内存修改的修改项（直接修改数值）
        "mem_"+"str":{  #这个key是修改项（单个游戏中的）中唯一标识符
            "offset": ["str",...],      # 十六进制列表
            "new_value": str/int/float,  # 新的值
        },
        ...
    }
}

```

并且，除增删改查外，还需要实现modifications和memory_changes的复制（同组/不同组）。


# 服务层（Agent/Server）


## 接口
**详细接口用法查阅http://127.0.0.1:8906/redoc**

```
### 内存修改
#### Agent -> Server （POST）
```json
{
    "id": "str",                   # （单个游戏中的）唯一标识符
    "process_name": "str",         # 进程名
    "address": "str",              # 16进制地址
    "value": "str"                 # 新的值
}
```

#### Server -> Agent （Return）
 #TODO

### 注入/还原
#### Agent -> Server （POST）
```json
{
    "id": "str",                   # （单个游戏中的）唯一标识符
    "process_name": "str",         # 进程名
    "bit": "str",                  # 32/64 进程位数 
    "address": "str",              # 16进制地址/字节数组bytearray 需要支持两种格式
    "injection_code": ["str",...], # 注入的汇编码或机器码，一条指令为一个元素，机器码格式类似于这样：c78760550000e8030000909090
    "restore_code": ["str",...]    # （可选）还原码
}
```

#### Server -> Agent （Return）
```json
{
    "code": "str", # 响应码
    "id": "str",   # （单个游戏中的）唯一标识符
    "state": bool | None # False-还原状态,True-注入状态,None-未知状态
}
```

### 游戏启动
#### Agent -> Server （POST）
```json
{
    "process_name": "str",  # 进程名
}
```

### 游戏终止
#### Agent -> Server （POST）
```json
{
    "process_name": "str",  # 进程名
}
```

```