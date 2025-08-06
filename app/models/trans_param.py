from typing import Optional, Union
from pydantic import BaseModel, Field, Json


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


class TransParam(BaseModel):
    token: str = Field(description="用户token")
    gamehelper_config: Optional[Union[Json[dict], dict]] = Field(
        description="游戏助手配置信息",
        default=None
    )
    gamecutter_config: Optional[Union[Json[dict], dict]] = Field(
        description="游戏切片配置信息",
        default=None
    )
