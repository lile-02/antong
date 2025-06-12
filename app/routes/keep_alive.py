from fastapi import APIRouter

from app.utils.log import LOG

LOG.debug("keep_alive 路由初始化")

router = APIRouter(prefix="/keep_alive", tags=["keep_alive"])

@router.get("/program_start")
def program_start():
    LOG.info("Program start")
    

@router.get("/program_stop")
def program_stop():
    LOG.info("Program stop")
    
LOG.debug("keep_alive 路由初始化完成")