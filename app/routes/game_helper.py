from fastapi import APIRouter

from app.models.game_helper import *
from app.config import *

from app.utils.log import LOG, log_decorator


import app.services.game_helper as game_helper

LOG.debug("game_helper 路由初始化")


router = APIRouter(prefix="/game_helper", tags=["game_helper"])


@log_decorator("routes.game_helper")
@router.post("/memory_changes", response_model=mode_memory_change_respond)
def memory_change(item: mode_memory_change):
    respond = mode_memory_change_respond(
        code=422, id=item.id, message="Invalid input")

    respond.code = 200
    respond.message = "success"
    return respond


# BUG 程序必须和游戏进程同时启动/同时关闭，否则就会导致逻辑混乱。
# BUG 没做内存回收，反复开关（几百次）会导致内存溢出
@log_decorator("routes.game_helper")
@router.post("/injection", response_model=mode_injection_respond)
def code_injection(item: mode_injection):
    respond = mode_injection_respond(code=422, id=None, msg="Invalid")

    if item.bit == "32":
        game_helper.code_injection(item, respond, "32")
    elif item.bit == "64":
        game_helper.code_injection(item, respond, "64")
    else:
        LOG.warning(f"无效位数：{item}")
        respond.code = 500
        respond.msg = "Invalid bit"

    if respond.code != 200:
        LOG.warning(f"注入失败：{item},{respond.msg}")

    LOG.debug(respond.model_dump_json())
    return respond


LOG.debug("game_helper 路由初始化完成")
