from typing import Optional, Union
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
    delay: Optional[Union[int, float]] = Field(
        description="操作延迟，单位秒。", example=0.5)

    def __getitem__(self, key: str) -> any:
        """支持下标访问，如 GameCutterAction['action_type']"""
        return getattr(self, key)


class GameCutterModel(BaseModel):
    process_name: str = Field(
        description="进程名", example="PlantsVsZombies.exe")
    recognition_model: str = Field(
        description="识别使用的模型", example="mita_model_1.pt")
    action_queues: dict[str, list[GameCutterAction]] = Field(
        description="操作队列。标签（key）是根据具体游戏定制的。", example=({"标签1": [{"action_type": "keyboard", "action_name": "a"}, {"action_type": "mouse", "action_name": "left_click", "action_coordinate": (100, 200), "delay": 0.5}, {"action_type": "keyboard", "action_name": "crtl+b"}]}))
    finish_tag: str = Field(
        description="结束标签：当程序内部获得此标签时认为游戏切片任务已经成功完成。结束标签的判定在action_queues执行之后，因此如果action_queues中有结束标签及相关操作，则执行逻辑为：action_queues -> 结束 -> finish_action。", default="finish", example="finish")
    finish_action: Optional[list[GameCutterAction]] = Field(
        description="结束操作：当游戏切片任务完成时，执行此操作。", default=[], example=[{"action_type": "keyboard", "action_name": "esc"}])
    alert_tag: Optional[str] = Field(
        description="警告标签：当检测到此标签时，程序会抛出log.error，但是如果在action_queues中，则继续执行。", default="unknown_game", example="unknown_game")
    alert_msg: Optional[str] = Field(
        description="警告信息：当检测到alert_tag时，抛出此信息。", default="未知游戏画面", example="未知游戏画面")
    timeout: Union[int, float] = Field(
        description="超时时间，单位秒。并不精确，实际超时时间可能会多几秒。", default=120, example=120)


class GameCutterModelResp(BaseModel):
    code: int = Field(description="响应码", default=520)
    msg: str | None = Field(description="响应信息", default=None)
    perpare: bool = Field(description="是否已经准备好", default=False)


LOG.debug("game_cutter 数据模型导入成功")
