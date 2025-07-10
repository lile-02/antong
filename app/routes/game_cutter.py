from app.utils.log import LOG, log_decorator
from app.models.game_cutter import *

import app.services.game_cutter as game_cutter

from fastapi import APIRouter


LOG.debug("game_cutter 路由初始化")

router = APIRouter(prefix="/game_cutter", tags=["game_cutter"])


@log_decorator("routes.game_cutter")
@router.post("/begin_game_cut")
def begin_game_cut(item: GameCutterModel):
    respond = GameCutterModelResp(
        code=422, msg="Invalid input", perpare=False)

    game_cutter.begin_game_cut(item, respond)

    LOG.debug(respond.model_dump_json())
    return respond


LOG.debug("game_cutter 路由初始化成功")
