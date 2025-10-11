# TODO 实际上应该根据使用哪些，动态的载入，不然内存占用太高了。
from app.AtGameHelper.routes.game_helper import router as game_helper_router
from app.AtGameHelper.routes.game_cutter import router as game_cutter_router
from app.Core.routes.keep_alive import router as keep_alive_router
from app.Core.routes.trans_param import router as trans_param_router
from app.Core.routes.debug import router as debug_router

__all__ = [
    game_helper_router,
    game_cutter_router,
    keep_alive_router,
    trans_param_router,
    debug_router
]
