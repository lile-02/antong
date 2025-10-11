from lib.base_serv.log import LOG, log_decorator
from app.AtGameCutter.models.game_cutter import *
from app.Core.models.trans_param import TransParam

import app.Core.core.config as config

import app.AtGameCutter.services.game_cutter as game_cutter
import app.Core.core.config as config

from fastapi import APIRouter, HTTPException, BackgroundTasks

import httpx


LOG.debug("game_cutter 路由初始化")

router = APIRouter(prefix="/game_cutter", tags=["game_cutter"])


@log_decorator(__name__)
@router.post("/game_cutter_interupt")
async def game_cutter_interupt():
    if not config.GAME_CUTTER_RUNNING:
        config.GAME_CUTTER_INTERRUPT = False
        return {"code": 400, "msg": "游戏切片未开始"}
    if config.GAME_CUTTER_INTERRUPT:
        return {"code": 400, "msg": "正在进行一个游戏切片中断"}
    config.GAME_CUTTER_INTERRUPT = True

    return {
        "code": 202,
        "msg": "游戏切片开始中断"
    }


@log_decorator(__name__)
@router.post("/begin_game_cut", response_model=GameCutterModelResp)
async def begin_game_cut(
    request: GamecutterRequest,
    background_tasks: BackgroundTasks,
):
    respond: GameCutterModelResp = GameCutterModelResp()
    respond.code = 520
    respond.msg = "[code:520]未知错误"
    # 验证token有效性
    if config.TRANS_PARAM.get(request.token) is None:
        raise HTTPException(status_code=400, detail="Invalid token")

    trans: TransParam = config.TRANS_PARAM[request.token]
    if trans.gamecutter_config is None:
        raise HTTPException(
            status_code=404,
            detail=f"No gamehelper_config found for token '{request.token}'."
        )

    # 获取游戏配置
    gamecutter_config: dict = trans.gamecutter_config
    LOG.debug(f"取得游戏切片完整配置: {gamecutter_config}")
    gamecutter = gamecutter_config.get("cutter_segment").get(request.id)
    LOG.debug(f"取得游戏切片单项配置: {gamecutter}")
    if gamecutter is None:
        raise HTTPException(
            status_code=404,
            detail=f"No gamecutter found for id '{request.id}'."
        )

    gamecutter["process_name"] = gamecutter_config.get("process_name")
    LOG.debug(f"取得process_name:{gamecutter['process_name']}")
    gamecutter_obj = GameCutterModel.model_validate(gamecutter)

    # 添加后台任务
    background_tasks.add_task(
        execute_game_cut,
        gamecutter_obj,
        request.callback_url,
        request.token
    )

    # 立即返回响应
    respond.code = 202
    respond.msg = "[code:202]任务已开始处理（不一定能成功完成）"
    return respond


async def execute_game_cut(gamecutter_obj: GameCutterModel, callback_url: str, token: str):
    """后台执行函数"""
    try:
        # 执行耗时操作
        respond = GameCutterModelResp()
        result = game_cutter.begin_game_cut(gamecutter_obj, respond)

        # 如果有回调URL，发送完成通知
        if callback_url:
            await notify_client(callback_url, {
                "status": "completed",
                "token": token,
                "result": result.model_dump()
            })
    except Exception as e:
        # 错误处理
        if callback_url:
            await notify_client(callback_url, {
                "status": "failed",
                "token": token,
                "error": str(e)
            })
        LOG.error(f"任务执行失败: {str(e)}")


async def notify_client(url: str, data: dict):
    """通知客户端回调"""
    async with httpx.AsyncClient() as client:
        try:
            await client.post(url, json=data, timeout=10)
        except Exception as e:
            LOG.error(f"回调通知失败: {str(e)}")

LOG.debug("game_cutter 路由初始化成功")
