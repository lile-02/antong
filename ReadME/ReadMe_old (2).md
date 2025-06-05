# 接口 POST
## 修改数值
### 负载  
```
{
    "game_id": str,            // 游戏ID
    "game_process": str,       // 游戏进程名
    "mem_address": str,        // 内存基址
    "mem_offset": str,         // 内存偏移
    "calculation_method": str  // 计算方法 add / sub / mul / div
    "value": int/float/double, // 新值
}
```
### 返回
```
{
    "code": int,
    "msg":  str,
    "data": {
        "prev_value" : int/float/double, // 原值
        "new_value" : int/float/double,  // 新值
    }
}
```
## 锁定数值
### 负载
```
{
    "game_id": str,            // 游戏ID
    "game_process": str,       // 游戏进程名
    "mem_address": str,        // 内存基址
    "mem_offset": str,         // 内存偏移
    "value": int/float/double, // 要锁定的数值
    "status": bool             // 锁定状态 true/false
}
```
### 返回
```
{
    "code": int,
    "msg":  str,
    "data": {
        "prev_value" : bool, // 原状态
        "new_value" : bool,  // 新状态
    }
}
```