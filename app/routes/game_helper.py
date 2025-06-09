from fastapi import APIRouter
from app.models.game_helper import *

router = APIRouter(prefix="/game_helper", tags=["game_helper"])

@router.get("/injection")
def code_injection():
    pass

@router.get("/memory_changes")
def memory_changes():
    pass