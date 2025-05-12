


COMMON_COMMAND = {
    "/help":{
        "aliass": "/?",
        "name" : "命令的名字",
        "desc" : "命令简介",
        "state" : { 
            "type" : "int", 
            "value" : int
        },
        "usage": "/example_command [参数1] [参数2] [参数3]...",
        "example": "/example_command add 100",
        "func": "self.example_command"
    },
}
