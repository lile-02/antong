from app.utils.log import LOG
try:
    from fastapi import FastAPI

    import fastapi_cdn_host

    from app.hello import router as hello_router

    import app.utils.msg_bot as msg_bot

    import app.routes as routes

    import sys
    import traceback
    import uvicorn
except Exception as e:
    import traceback
    LOG.error(f"Error: {e}", exc_info=True)
    msg_bot.send_msg_priority(f"Error: {e}\n{traceback.format_exc()}")


def global_exception_handler(exctype, value, traceback):
    LOG.debug(f"捕获到未处理异常:{exctype} {value} {traceback}")


try:
    sys.excepthook = global_exception_handler

    app = FastAPI()
    fastapi_cdn_host.patch_docs(app)

    app.include_router(hello_router, tags=["welcome"])
    app.include_router(routes.game_helper_router)
    app.include_router(routes.game_cutter_router)
    app.include_router(routes.keep_alive_router)
    app.include_router(routes.trans_param_router)
except Exception as e:
    LOG.error(f"Error: {e}", exc_info=True)
    msg_bot.send_msg_priority(f"Error: {e}\n{traceback.format_exc()}")


@app.get("/")
def root():
    return {"message": "Hello World"}


if __name__ == '__main__':
    LOG.debug("主程序启动")

    try:
        uvicorn.run(app,
                    host="127.0.0.1",
                    port=8906,
                    log_level="debug",
                    log_config={
                        "version": 1,
                        "disable_existing_loggers": False,
                        "formatters": {
                            "default": {
                                "()": "uvicorn.logging.DefaultFormatter",
                                "fmt": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                                "use_colors": False
                            },
                            "access": {
                                "()": "uvicorn.logging.AccessFormatter",
                                "fmt": '%(asctime)s - %(client_addr)s - "%(request_line)s" %(status_code)s',
                                "use_colors": False
                            }
                        },
                        "handlers": {
                            "default": {
                                "formatter": "default",
                                "class": "logging.StreamHandler",
                                "stream": "ext://sys.stderr"
                            },
                            "access": {
                                "formatter": "access",
                                "class": "logging.StreamHandler",
                                "stream": "ext://sys.stderr"
                            }
                        },
                        "loggers": {
                            "uvicorn": {"handlers": ["default"], "level": "DEBUG"},
                            "uvicorn.error": {"level": "DEBUG"},
                            "uvicorn.access": {"handlers": ["access"], "level": "DEBUG", "propagate": False}
                        }
                    })
    except Exception as e:
        LOG.error(f"Error: {e}", exc_info=True)
        msg_bot.send_msg_priority(f"Error: {e}\n{traceback.format_exc()}")

r""" 调试编译
pyinstaller --hidden-import=uvicorn --hidden-import=h11 --hidden-import=numpy --collect-all numpy --add-binary="./.conda/Lib/site-packages/keystone/keystone.dll;keystone" --onedir --name at_helper_debug main.py

单个.exe文件
pyinstaller --hidden-import=uvicorn --hidden-import=h11 --hidden-import=numpy --collect-all numpy --add-binary="./.conda/Lib/site-packages/keystone/keystone.dll;keystone" -F --name at_helper_debug main.py
"""

r"""分发编译
pyinstaller --hidden-import=uvicorn --hidden-import=h11 --hidden-import=numpy --collect-all numpy --add-binary="./.conda/Lib/site-packages/keystone/keystone.dll;keystone" --noconsole --onedir --name at_helper main.py
"""
