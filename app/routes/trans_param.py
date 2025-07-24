from fastapi import APIRouter

from app.utils.log import LOG
from app.models.trans_param import *

LOG.debug("trans_param 路由初始化")

router = APIRouter(prefix="/trans_param", tags=["trans_param"])


@router.post("/transmission_parameters")
def transmission_parameters(data: TransParam):
    '''
    接受透传参数，全部的参数在一个json里。
    '''
    global TRANS_PARAM

    respond = TransParamResponse(code=520, msg="未知错误")

    try:
        TRANS_PARAM = data.data
        LOG.debug(f"收到透传参数：{TRANS_PARAM}")
        respond.code = 200
        respond.msg = "收到透传参数."
    except Exception as e:
        LOG.error(f"解析透传参数失败：{e}")

        respond.code = 400
        respond.msg = "解析透传参数失败."

    return respond


LOG.debug("trans_param 路由初始化完成")
