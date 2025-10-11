from fastapi import APIRouter
from pydantic import ValidationError

from lib.base_serv.log import LOG
from app.Core.models.trans_param import *

from app.Core.core.exceptions import TransParamInitError

import app.Core.core.config as config

import app.Core.services.trans_param as trans_param_service

LOG.debug("trans_param 路由初始化")

router = APIRouter(prefix="/trans_param", tags=["trans_param"])


@router.post("/transmission_parameters")
def transmission_parameters(request: TransParamRequest):
    '''
    接受透传参数，全部的参数在一个json里。
    '''
    respond = TransParamResponse(code=520, msg="未知错误")

    try:
        trans_param_obj = TransParam.model_validate(request.data)

        is_fisrt = True  # 是否是(这个token)第一次收到透传参数
        if trans_param_obj.token in config.TRANS_PARAM:
            is_fisrt = False
            # 参数重复，进行初始化 这个位置主要是清理别的数据

        # INFO 约定：收到透传，意味着一次新的游戏，因此要将旧的数据全部覆写。
        # 虽然，每次游戏的token都是不同的，理论上下面这行代码永远都不会真正实现
        # 但我也不知道这行代码是为了防什么的
        # BUG 不应该太过依赖token，应该用别的东西来标识不同的游戏，token只是用来在日志里方便查阅的
        config.TRANS_PARAM[trans_param_obj.token] = trans_param_obj

        config.LAST_TRANS_PARAM = trans_param_obj

        # 根据上面的那个收到透传意味着开新游戏的约定
        # 接下来应当进行初始化
        try:
            trans_param_service.init(trans_param_obj)
        except TransParamInitError as e:
            LOG.error(f"[code:400]【透传参数-路由层】初始化失败：{e}")
            respond.code = 400
            respond.msg = f"[code:400]{str(e)}"
            return respond

        respond.code = 200
        respond.msg = "[code:200]收到透传参数.已处理完毕"
    except ValidationError as e:
        LOG.error(f"【透传参数-路由层】缺少参数：{e}")
        respond.code = 422
        respond.msg = f"[code:422]{str(e)}"

    except Exception as e:
        LOG.error(f"[code:400]【透传参数-路由层】解析透传参数失败：{e}")
        respond.code = 400
        respond.msg = "[code:400]解析透传参数失败."

    return respond


LOG.debug("trans_param 路由初始化完成")
