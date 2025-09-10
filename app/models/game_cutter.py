from typing import Optional, Union, Any
from pydantic import BaseModel, Field

from app.utils.log import LOG

from app.docs import Docstrings

LOG.debug("game_cutter 数据模型导入")


class GamecutterDictParent():
    """
    字典父类，用于实现类似字典的操作
    """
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


class GamehelperBaseModifier(BaseModel, GamecutterDictParent):
    """ 游戏切片配置的基类
    完整文档请参考 `docs.Docstrings.GAMEXXX_BASE_MODIFIER`
    """
    __doc__ = Docstrings.GAMEXXX_BASE_MODIFIER

    process_name: str = Field(
        description="进程名", example="PlantsVsZombies.exe")

    # agent
    agent_save_slot: dict = Field(
        description="使用的存档槽位",
        examples=[{"源存档路径1": "目标存档路径1", "源存档路径2": "目标存档路径2"}]
    )


class GamecutterRequest(GamehelperBaseModifier):
    token: str = Field(
        description="用户token，设置默认default是为了兼容一些情况",
        default="default")
    id: str = Field(
        description="具体切片情景外部关联ID：（实际使用md5，这里简化）（组内）唯一标识符",
        examples=["pvz_level_10"])
    callback_url: str = Field(
        description="回调地址，用于通知游戏切片结果"
    )


class GameCutterAction(BaseModel, GamecutterDictParent):
    """
    单个操作的配置。
    """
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


class GameCutterModel(GamehelperBaseModifier):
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
