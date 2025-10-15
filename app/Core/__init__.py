from fastapi import FastAPI
from app.Core.routes.debug import router as debug_router
from app.Core.routes.keep_alive import router as game_helper_router
from app.Core.routes.trans_param import router as trans_param_router

app_core = FastAPI()
app_core.include_router(debug_router)
app_core.include_router(game_helper_router)
app_core.include_router(trans_param_router)

__all__ = ["app_core"]
