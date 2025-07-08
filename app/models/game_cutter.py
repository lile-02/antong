from operator import index
from typing import Optional
from pydantic import BaseModel, Field

from app.utils.log import LOG

LOG.debug("game_cutter 数据模型导入")


class GameCutterAction(BaseModel):
    action_type: str = Field(
        description="操作类型", example="mouse", pattern="^(mouse|keyboard)$")
    action_name: str = Field(
        description='''操作按键。
        鼠标含left_click, right_click, middle_click等，
        键盘含键盘按键名（不区分大小写）。
        组合键使用“+”连接，如shift+a''', example="left_click")
    action_coordinate: Optional[tuple[int, int]] = Field(
        description="操作坐标，仅鼠标操作需要", example=(100, 200))


class GameCutterModel(BaseModel):
    process_name: str = Field(
        description="进程名", example="PlantsVsZombies.exe")
    action_queues: dict[str, list[GameCutterAction]] = Field(
        description="操作队列。标签（key）是根据具体游戏定制的。", example=({"标签1": [{"action_type": "keyboard", "action_name": "a"}, {"action_type": "mouse", "action_name": "left_click", "action_coordinate": (100, 200)}, {"action_type": "keyboard", "action_name": "crtl+b"}]}))


class GameCutterModelResp(BaseModel):
    code: int = Field(description="响应码", default=520)
    msg: str | None = Field(description="响应信息", default=None)
    perpare: bool = Field(description="是否已经准备好", default=False)


LOG.debug("game_cutter 数据模型导入成功")
