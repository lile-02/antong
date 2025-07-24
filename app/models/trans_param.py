from typing import Optional, Union
from pydantic import BaseModel, Field


class TransParamResponse(BaseModel):
    code: int = Field(description="响应码", default=520)
    msg: str | None = Field(description="响应信息", default=None)


class TransParam(BaseModel):
    data: dict = Field(description="不含嵌套结构的透传参数字典。")
