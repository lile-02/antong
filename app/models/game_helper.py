from typing import Any, Optional, Union
from pydantic import BaseModel, Field

from app.utils.log import LOG

LOG.debug("game_helper 数据模型导入")


class GamehelperDictParent():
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


class GamehelperBaseModifier(BaseModel, GamehelperDictParent):
    """
    所有修改器配置的通用基类。
    所有修改器通用的字段都应该定义在这里。
    主要分为三类：
        无前缀 - 后端字段
        client_ - 前端字段
        admin_ - 后台字段
    各类字段严格隔离，功能单一。
    """

    """
    INFO 无前缀的是后端字段
    """

    # 模式：1:注入/还原模式; 2:内存操作模式"
    mode: Optional[int] = Field(
        default=None,
        description="用于识别和管理修改器状态的通用模式字段")

    reg: dict = Field(
        description="注册表，用于存储此修改项相关信息",
        default={}
    )

    """
    INFO 以下这些字段去除 client_ 就是3A那边(前端)的真实字段

    以后有其他公司的话，就和他们统一用client_开头的字段名，这样能区分开来哪些是前端用到的，哪些是后端用到的。
    """
    client_name: str = Field(
        description="前端专用名称字段",
        examples=["锁定太阳"],
        default=None)

    client_at_gameId: str = Field(
        description="安通游戏ID。用于告诉前端，这是哪个游戏的修改器",
        examples=["123456"],
        default=None)

    """
    INFO 以下这些字段是后台数据库做参考用的字段，前端不用管，后端也不用管。
    """

    admin_version: str = Field(
        description="(仅供前端，后端不实际使用字段)修改器版本号，通常和游戏版本一致",
        examples=["1.0.0"],
        default=None)


class GamehelperRequest(GamehelperBaseModifier):  # 基础路由

    token: str = Field(
        description="用户token，设置默认default是为了兼容一些情况",
        default="default")
    id: str = Field(
        description="修改项外部关联ID：（实际使用md5，这里简化）（组内）唯一标识符",
        examples=["lock_sun_999"])

    # # 不实际使用，实则写在后台配置文件。

    # INFO 这下面一团可能是屎山，因为在上面已经定义了 extra 扩展

    process_id: int = Field(
        description="(停用)进程ID",
        exampless=[1234],
        default=0)

    bit: str = Field(
        description="进程位数",
        examples=["64"],
        default="64")

    mode: int = Field(
        description="模式：1:注入/还原模式; 2:内存操作模式; 3:复合模式",
        examples=[1],
        default=1)

    process_name: Optional[str] = Field(
        description="进程名：同一个进程会被认为是同一组",
        examples=["PlantsVsZombies.exe"],
        default=None)

    module: Optional[str] = Field(
        description="注入点所在的模块名",
        examples=["PlantsVsZombies.exe"],
        default=None)
    offset: Optional[str] = Field(
        description="模块内部偏移",
        examples=["0x1000"],
        default=None)
    aob_code: Optional[str] = Field(
        description="注入点特征码。不做搜索功能，仅用于验证注入点是否正确。",
        examples=["8B 81 FC 00 00 00 C3"],
        default=None)
    injection_code: list[str] = Field(
        description="注入的汇编码或机器码，一条指令为一个元素。机器码同样是一条指令一个元素", examples=[[
            "mov dword ptr [edi + 0x5560], 1000",
            "nop",
            "nop",
            "nop",
            "↓机器码表达",
            "c78760550000e8030000",
            "90",
            "90",
            "90"]],
        default=None)
    restore_code: Optional[list[str]] = Field(
        description="还原的汇编码或机器码，一条指令为一个元素,同injection_code",
        default=None)
    base_module: str = Field(
        description="内存操作的基指针所在的模块",
        examples=["PlantsVsZombies.exe"],
        default=None)
    base_offset: str = Field(
        description="内存操作的基指针偏移",
        examples=["0x1000"],
        default=None)
    offset_array: Optional[list[str]] = Field(
        description="内存操作的偏移队列",
        examples=[["0x10", "0x25"]],
        default=None)
    locked: Optional[bool] = Field(
        description="内存修改后是否锁定这个值",
        exampless=[False],
        default=None)
    new_value: Any = Field(
        description="内存操作的值",
        examples=["1000"],
        default=None)
    memory_type: Optional[str] = Field(
        description="内存操作的类型，常用：int/str/float/byte",
        examples=["int"],
        default=None)
    arithmetic_operation: Optional[str] = Field(
        description="内存操作的算术运算符，常用：add/sub/mul/div。当这个值不为None时，memory_value必须为数字，并且作为加(减/乘/除)数(后面那一个)",
        examples=["add"],
        default=None)
    arithmetic_reverse: Optional[bool] = Field(
        description="是否反向运算。为True时, memory_value作为被加(减/乘/除)数(前面那一个)。",
        exampless=[False],
        default=None)


class ModeInjection(GamehelperBaseModifier):
    """
    注入模式
    """
    module: str = Field(
        description="注入点所在的模块名",
        examples=["PlantsVsZombies.exe"])
    offset: str = Field(
        description="模块内部偏移",
        examples=["0x1000"])
    aob_code: str = Field(
        description="注入点特征码。不做搜索功能，仅用于验证注入点是否正确。",
        examples=["8B 81 FC 00 00 00 C3"])
    injection_code: list[str] = Field(
        description="注入的汇编码或机器码，一条指令为一个元素。机器码同样是一条指令一个元素", examples=[
            "mov dword ptr [edi + 0x5560], 1000",
            "nop",
            "nop",
            "nop",
            "↓机器码表达",
            "c78760550000e8030000",
            "90",
            "90",
            "90"])
    restore_code: list[str] = Field(
        description="还原的汇编码或机器码，一条指令为一个元素,同injection_code")


class ModeMemoryOperation(GamehelperBaseModifier):
    """
    内存操作模式
    """
    base_module: str = Field(
        description="内存操作的基指针所在的模块",
        examples=["PlantsVsZombies.exe"])
    base_offset: str = Field(
        description="内存操作的基指针偏移",
        examples=["0x1000"])
    offset_array: list[str] = Field(
        description="多级指针队列，用于定位到需要修改的内存地址",
        examples=[["0x10", "0x25"]])
    locked: bool = Field(  # TODO
        description="内存修改后是否锁定这个值",
        exampless=[False],
        default=False)
    new_value: Any = Field(
        description="内存操作的值",
        examples=["1000"])
    memory_type: str = Field(
        description="内存操作的类型，常用：int/str/float/byte",
        examples=["int"])
    type_extend_length: Optional[int] = Field(
        description="memroy_type = str 时使用，控制读取的长度。",
        examples=[4],
        default=None)
    type_extend_encoding: Optional[str] = Field(
        description="memroy_type = str 时使用，控制读取的编码。",
        examples=["utf-8"],
        default=None)
    type_extend_ctype: Optional[str] = Field(
        description="memroy_type = ctype 时使用，就是ctypes的类型。",
        examples=["char"],
        default=None)
    arithmetic_operation: Optional[str] = Field(
        description="内存操作的算术运算符，常用：add/sub/mul/div。当这个值不为None时，memory_value必须为数字，并且作为加(减/乘/除)数(后面那一个)",
        examples=["add"],
        default=None)
    arithmetic_reverse: bool = Field(
        description="是否反向运算。为True时, memory_value作为被加(减/乘/除)数(前面那一个)。",
        exampless=[False],
        default=False)


class ModeComposite(GamehelperBaseModifier):
    """
    复合模式，用于组合多个修改器
    """
    modifier_array: list[str] = Field(
        description="修改器数组，用于组合多个修改器",
        examples=[
            ["id_ptr_unlimited_life", "id_unlimited_life"]
        ])


class GamehelperRespond(BaseModel):
    code: int = Field(description="响应码", default=520)
    msg: Optional[str] = Field(description="响应信息", default=None)
    id: Optional[str] = Field(description="唯一标识符", default=None)
    state: int = Field(
        description="注入/还原状态，0:修改关闭;1:修改打开;-1:异常 \n 内存操作状态, 1:成功, -1:异常", default=-1)


LOG.debug("game_helper 数据模型导入成功")
