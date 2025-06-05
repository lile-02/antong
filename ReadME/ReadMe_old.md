


# 分包
\r\n

# 服务端发送
## （TODO） Socket 传输数据的 编码 与 完整性校验机制
### 服务端明码发送
```
{
    "MD5" = "", // 发送数据的解码后的MD5校验值
    "data" = "" // 发送的加密数据（RSA）
    "KEY" = "" // 服务端公钥
}
```

服务端公钥：
服务端私钥：
客户端公钥：
客户端私钥：

## 索引页
索引页存储了服务端完整的数据，但是在实际使用中，会根据客户端需求（使用common_command_list里命令来获取）进行裁剪。

客户端发送字符串，服务端返回json
| 客户端发送内容       | 服务端返回内容       |
| -------------------- | -------------------- |
| /help                | 返回完整的索引页json |
| /common_command_list | 返回公共命令列表json |
| ……                   | ……                   |

完整索引页如下：
```
{
    "common_command" = { // 这类命令用来控制服务端的一些功能，不要暴露给用户
        "alias":[""],      
        "sub": = {
                // 命令结构与 command_list 相同
        },
    },

    "game_command" = { // 这类命令会根据具体游戏变化
        "alias" :[""],
        "sub" : {
            "/example_command" : {
                "alias": ["/example_command_alias_1","/example_command_alias_2"] // 别名，使用别名也可以调用命令
                "show_name" : "命令外部显示名字",
                "desc" : "命令简介",
                "state" : { 
                    // 命令所绑定的数据的数据类型，int/float/bool等
                    "type" : "int", 
                    "value" : int
                },
                "usage": "/example_command [参数1] [参数2] [参数3]...",
                "example": "/example_command add 100",// 示例用法
                "func": "self.example_command" // 直接调用方法
            },
            "/example_command2" : {
                ......
            },
            ......
        }
    }
}
```

## 返回
### 正确返回
使用json，结构如下
```
{
    "code": 200,
    "message": "success"
    "command": {
        "name": "/example_command",
        "status": { // 变更后的状态
            "type": "int",
            "value": int
        }
    }
}
```

### 错误返回
使用json，结构如下
```
{
    "code": 404,
    "message": "Command not found"
}
```

| 错误码 | 描述                   |
| ------ | ---------------------- |
| 404    | 命令不存在             |
| 405    | 用法不允许（参数错误） |

# 日志

| 等级     |
| -------- |
| DEBUG    |
| INFO     |
| WARNNING |
| ERROR    |
| FATAL    |