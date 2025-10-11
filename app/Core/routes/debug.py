from lib.base_serv.log import LOG, log_decorator

from fastapi import APIRouter

import inspect

LOG.debug("debug 路由初始化")

router = APIRouter(prefix="/debug", tags=["debug"])


@log_decorator("routes.game_helper")
@router.get("/global_var")
def get_global_var():
    user_globals = {
        name: value
        for name, value in globals().items()
        if not name.startswith('__')
        and not inspect.isfunction(value)
        and not inspect.isclass(value)
        and not inspect.ismodule(value)
        and not callable(value)  # 排除所有可调用对象（包括 lambda、方法等）
    }

    LOG.debug(f"全局变量：{user_globals}")


LOG.debug("debug 路由初始化完成")
