
from fastapi import FastAPI

import fastapi_cdn_host

from app.hello import router as hello_router
from app.utils.log import LOG

import app.utils.msg_bot as msg_bot

import app.routes as routes

import sys


def global_exception_handler(exctype, value, traceback):
    LOG.debug(f"捕获到未处理异常:{exctype} {value} {traceback}")


sys.excepthook = global_exception_handler

app = FastAPI()
fastapi_cdn_host.patch_docs(app)

app.include_router(hello_router, tags=["welcome"])
app.include_router(routes.game_helper_router)
app.include_router(routes.game_cutter_router)
app.include_router(routes.keep_alive)


@app.get("/")
def root():
    return {"message": "Hello World"}


if __name__ == '__main__':
    import uvicorn

    LOG.debug("主程序启动")

    try:
        uvicorn.run(app,
                    host="127.0.0.1",
                    port=8906,
                    log_level="debug")
    except Exception as e:
        LOG.debug(f"Error: {e}")

# 调试编译 pyinstaller --add-data="./.conda/Lib:Lib" --onedir --name at_helper main.py

# 分发编译 pyinstaller --noconsole --add-data="./.conda/Lib:Lib" --onedir --name at_helper main.py
