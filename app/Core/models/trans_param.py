from typing import Optional, Union, Dict, Any
from pydantic import BaseModel, Field, field_validator
import json


class TransParamDictParent(BaseModel):
    '''
    透传参数的字典父类
    用于实现类似字典的操作
    '''
    class Config:
        extra = "allow"

    def get(self, key, default=None):
        return getattr(self, key, default)

    def __setitem__(self, key, value):
        setattr(self, key, value)

    def __getitem__(self, key: str) -> Any:
        if not hasattr(self, key):
            raise KeyError(
                f"'{type(self).__name__}' object has no attribute '{key}'")
        return getattr(self, key)


class TransParamRequest(BaseModel):
    data: dict = Field(
        description="不含嵌套结构的透传参数字典。")


class TransParamResponse(BaseModel):
    code: int = Field(
        description="响应码",
        default=520)
    msg: Optional[str] = Field(
        description="响应信息",
        default=None)


class TransParam(TransParamDictParent):
    token: str = Field(description="用户token")
    gamehelper_config: Optional[Union[Dict[str, Any], str]] = Field(  # fxxk 为什么会有可能是 str 类型？？？
        description="游戏助手配置信息",
        default=None
    )
    gamecutter_config: Optional[Union[Dict[str, Any], str]] = Field(
        description="游戏切片配置信息",
        default=None
    )

    @field_validator('gamehelper_config', 'gamecutter_config', mode='before')
    def parse_json_string(cls, v):
        if isinstance(v, str):
            try:
                # 递归解析多重转义的JSON字符串
                while True:
                    try:
                        parsed = json.loads(v)
                        if isinstance(parsed, str):
                            v = parsed  # 如果解析后仍是字符串，继续尝试解压
                        else:
                            return parsed  # 成功解析为字典/非字符串时返回
                    except json.JSONDecodeError:
                        # 如果无法解析且字符串有外层引号，尝试去除
                        if v.startswith('"') and v.endswith('"'):
                            v = v[1:-1]
                        else:
                            raise ValueError(
                                "Invalid JSON string after stripping quotes")
            except Exception as e:
                raise ValueError(f"Failed to parse JSON string: {e}")
        return v  # 直接返回非字符串输入（如字典）
