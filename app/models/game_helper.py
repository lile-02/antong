from typing import Optional
from pydantic import BaseModel, Field

from app.utils.log import LOG

LOG.debug("game_helper 数据模型导入")


class mode_memory_change(BaseModel):  # 内存修改
    id: str          # （组内）唯一标识符
    process_name: str  # 进程名，同一个进程会被认为是同一组
    address: str      # 16进制地址
    value: str        # 新的值


class mode_memory_change_respond(BaseModel):
    code: int    # 响应码
    id: str      # 唯一标识符
    message: str  # 响应信息


class EndJmpModel(BaseModel):  # BUG 没有引用aob
    address: str = Field(description="16进制地址",
                         example="0x008AF815", default="")
    code: list[str] = Field(description="指令集", example=[
                            "jmp 0x0041BA7C"], default=[""])


class mode_injection(BaseModel):  # 注入/还原
    id: str = Field(description="外部关联ID：（实际使用md5，这里简化）（组内）唯一标识符",
                    example="lock_sun_999")
    process_name: str = Field(
        description="进程名：同一个进程会被认为是同一组", example="PlantsVsZombies.exe")
    bit: str = Field(description="程序位数", example="32")
    module: str = Field(description="注入点所在的模块名", example="PlantsVsZombies.exe")
    offset: str = Field(description="模块内部偏移", example="0x1000")
    aob_code: Optional[str] | None = Field(
        description="注入点特征码。不做搜索功能，仅用于验证注入点是否正确。", example="8B 81 FC 00 00 00 C3")
    # address: str = Field(description="16进制地址/字节数组", example="0x8af800")
    # override_mode: bool = Field(
    #     description="覆写模式：如果True则直接覆盖原码，不另外设置内存空间和跳转", example=False)
    injection_code: list[str] = Field(description="注入的汇编码或机器码，一条指令为一个元素。机器码同样是一条指令一个元素", example=[
        "mov dword ptr [edi + 0x5560], 1000",
        "nop",
        "nop",
        "nop",
        "↓机器码表达",
        "c78760550000e8030000",
        "90",
        "90",
        "90"],)
    restore_code: list[str] = Field(
        description="还原的汇编码或机器码，一条指令为一个元素,同injection_code")
    # end_jmp: Optional[EndJmpModel] | None = Field(
    #     description="（可选）（如果restore_code不为空则必填）注入尾部的汇编指令（address是原来的码的地址，code一般填写一个完整的jmp 0x000000，即原来的码jmp去的地址）。单独写成一个字段是为了防止遗忘。", default=EndJmpModel())


class mode_injection_respond(BaseModel):
    code: int = Field(description="响应码", default=520)
    msg: Optional[str] = Field(description="响应信息", default=None)
    id: Optional[str] = Field(description="唯一标识符", default=None)
    state: int = Field(
        description="注入/还原状态，0:修改关闭;1:修改打开;-1:异常", default=-1)


LOG.debug("game_helper 数据模型导入成功")
