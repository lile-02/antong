from fastapi import FastAPI
from app.AtGameCutter.routes.game_cutter import router as game_cutter_router

app_game_cutter = FastAPI()
app_game_cutter.include_router(game_cutter_router)

__all__ = [
    "app_game_cutter",
]
