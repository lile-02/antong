from fastapi import FastAPI
from app.AtGameHelper.routes.game_helper import router as game_helper_router

app_game_helper = FastAPI()
app_game_helper.include_router(game_helper_router)

__all__ = [
    "app_game_helper"
]
