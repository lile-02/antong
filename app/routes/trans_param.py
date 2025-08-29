from fastapi import APIRouter
from pydantic import ValidationError

from app.utils.log import LOG
from app.models.trans_param import *

import app.config as config

LOG.debug("trans_param 路由初始化")

router = APIRouter(prefix="/trans_param", tags=["trans_param"])


@router.post("/transmission_parameters")
def transmission_parameters(request: TransParamRequest):
    '''
    接受透传参数，全部的参数在一个json里。
    '''
    respond = TransParamResponse(code=520, msg="未知错误")

    try:
        LOG.debug(f"收到透传参数：{request.data}")

        trans_param_obj = TransParam.model_validate(request.data)

        if trans_param_obj.token in config.TRANS_PARAM:
            # 参数重复，进行初始化 这个位置主要是清理别的数据
            pass

        # INFO 约定：收到透传，意味着一次新的游戏，因此要将旧的数据全部覆写。
        config.TRANS_PARAM[trans_param_obj.token] = trans_param_obj

        config.LAST_TRANS_PARAM = trans_param_obj

        respond.code = 200
        respond.msg = "收到透传参数.已处理完毕"
    except ValidationError as e:
        LOG.error(f"缺少参数：{e}")
        respond.code = 422
        respond.msg = str(e)

    except Exception as e:
        LOG.error(f"解析透传参数失败：{e}")
        respond.code = 400
        respond.msg = "解析透传参数失败."

    return respond


LOG.debug("trans_param 路由初始化完成")
