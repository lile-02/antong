# 需求
1.玩家在客户端可以通过某种操作，由客户端间接调用接口，实现对游戏数据的修改。

# 名词解释
| 名词              | 解释                           |
| ----------------- | ------------------------------ |
| 操作operate       | 在服务层最终表示为一条汇编指令 |
| 指令command       | 即若干个操作的有序集           |
| 指令集command_set | 即若干个指令的有序集           |

# 表示层（客户端）
pass

# 数据层（后台）
## 数据库
### 表1 game_info
一个游戏为一条记录，包含以下键值：
```json
{
    "id":int,               // 【自动生成】按创建顺序分配的ID
    "game_id": str,         // 安通的（游戏）ID
    "game_version": str,    // 游戏版本
    "command_set_id":str,   // 【自动生成】指令集id 由 id+version 编码生成
    // 同时这个id也是应当告诉外部调用的id
    "attr":{},                 // （可选）附加属性
}
```

### 表2 command_info
指令（子项）和指令集（父项）的关系为#XXX关联表
即一个父项有多个子项，同时一个子项可能归属于多个父项

指令包含以下键值：
```json
{
    "id": str,         //【自动生成】按创建顺序分配的ID
    "name": str,       // 指令名
    "desc": str,       // 指令描述
    "sort": int,       // 指令在指令集中的顺序；主要是给客户端排序用的 0 在最前面
    "operate_queue": [ // 操作队列，有序队列，从 index 0 开始依次执行，每个元素是一个操作
        ...
    ],
    // "operate_queue": { // 备选
    //     "0":...,
    //     "1":...,
    //     ...
    // },
    "attr":{ // （可选）附加属性
    },         
}
```
#### 操作的结构
```json
{
    "game_process": str,       // 进程名
    "mem_address": str,        // 一级基址
    "mem_offset": [str,...],   // 内存偏移，进制按通用格式解析(0x、0b、0o等)
    "inject":str,              // 注入类型 全部 或 AOB
    "func": str,               // 服务层接口
    "params": {                // 参数
        ...
    },
    "rule": str, // # TODO python rule engine
    "attr": { // （可选）附加属性
    }
}
```
##### 在同一个队列的操作
如果满足 内存基址 && 内存偏移 && 注入类型 && 在队列中连续 相同。则在服务层会合并执行。

#### （AI生成）指令集与指令的关联表
#HACK 有待商榷
```sql
-- 关联表：记录父子关系（多对多）
CREATE TABLE CommandSet_Command (
  command_set_id VARCHAR(255),
  command_id VARCHAR(255),
  -- 可选字段：排序、子项在父项中的附加属性（如权重）
  sort_order INT,
  PRIMARY KEY (command_set_id, command_id),  -- 联合主键
  FOREIGN KEY (command_set_id) REFERENCES CommandSet(command_set_id) ON DELETE CASCADE,
  FOREIGN KEY (command_id) REFERENCES Command(command_id) ON DELETE CASCADE
);
```

## 接口（对外的）
### GET 获取指令集

#### 参数
| 参数名         | 类型 | 说明     |
| -------------- | ---- | -------- |
| command_set_id | str  | 指令集ID |
| **kwargs       | dict | 其他参数 |


#### 返回
```json
{
    "指令的id": {
        "name":str,
        "desc":str,
        "sort":int,  // 给客户端排序用的
    },
    ...
}
```

### POST 调用指令
#### 参数
| 参数名     | 类型 | 说明     |
| ---------- | ---- | -------- |
| command_id | str  | 指令ID   |
| **kwargs   | dict | 其他参数 |

#### 返回
等待服务层返回。 #XXX


# 服务层（云电脑）

## 接口（AI生成）
待确认可用 #HACK

### 核心数据类型
```python
from typing import Union
from enum import Enum

class OperandSize(Enum):
    BYTE = 8
    WORD = 16
    DWORD = 32
    QWORD = 64

Operand = Union[str, int, tuple]  # 寄存器名/立即数/内存地址元组
```

### 汇编命令分类接口
#### 数据传送指令
```python
def mov(dest: Operand, src: Operand, size: OperandSize = None) -> str:
    """MOV指令：dest = src"""

def lea(dest: str, src: tuple) -> str:
    """加载有效地址：dest = address of src"""
```

#### 算术运算
```python
def add(dest: Operand, src: Operand, size: OperandSize = None) -> str:
    """ADD指令：dest += src"""

def sub(dest: Operand, src: Operand, size: OperandSize = None) -> str:
    """SUB指令：dest -= src"""

def inc(dest: Operand, size: OperandSize = None) -> str:
    """INC指令：dest += 1"""
```

#### 逻辑运算
```python
def and_(dest: Operand, src: Operand, size: OperandSize = None) -> str:
    """AND指令：dest &= src"""

def or_(dest: Operand, src: Operand, size: OperandSize = None) -> str:
    """OR指令：dest |= src"""

def xor(dest: Operand, src: Operand, size: OperandSize = None) -> str:
    """XOR指令：dest ^= src"""
```

#### 流程控制
```python
def jmp(target: Union[str, int]) -> str:
    """无条件跳转：jmp target"""

def call(target: Union[str, int]) -> str:
    """函数调用：call target"""

def ret(offset: int = 0) -> str:
    """函数返回：ret [offset]"""
```

#### 堆栈操作
```python
def push(src: Operand, size: OperandSize = None) -> str:
    """压栈操作：push src"""

def pop(dest: Operand, size: OperandSize = None) -> str:
    """出栈操作：pop dest"""
```

#### 系统调用
```python
def syscall() -> str:
    """执行系统调用：syscall"""

def int_(interrupt_num: int) -> str:
    """软中断：int interrupt_num"""
```

### 辅助函数
```python
def mem_addr(base_reg: str = None, 
             index_reg: str = None,
             displacement: int = 0,
             scale: int = 1) -> tuple:
    """构造内存操作数：base_reg + index_reg*scale + displacement"""
    return ("mem", base_reg, index_reg, scale, displacement)

def label(name: str) -> str:
    """定义标签位置：name:"""
    return f"{name}:"

def comment(text: str) -> str:
    """生成汇编注释：; text"""
    return f"; {text}"
```