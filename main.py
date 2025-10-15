from lib.base_serv.log import LOG
import sys
import lib.base_serv.msg_bot as msg_bot

try:
    from fastapi import FastAPI, Request
    # from fastapi.responses import Response

    # from lib.debug_serv.debug_handlers import register_global_handlers

    from app.Core.core.hello import router as hello_router

    # import app.AtGameHelper.routes as routes
    import app.Core.middleware as global_middleware

    import traceback
    import uvicorn
    import json
    import fastapi_cdn_host
    import signal
    import argparse
except Exception as e:
    import traceback
    LOG.error(f"Error: {e}", exc_info=True)
    msg_bot.send_msg_priority(f"Error: {e}\n{traceback.format_exc()}")
    sys.exit(1)


def global_exception_handler(exctype, value, traceback):
    LOG.debug(f"捕获到未处理异常:{exctype} {value} {traceback}")


def validate_port(value):
    port = int(value)
    if 1 <= port <= 65535:
        return port
    raise argparse.ArgumentTypeError(f"无效端口号: {value} (必须为 1-65535)")


try:
    sys.excepthook = global_exception_handler

    LOG.debug("注册启动参数解析器")
    # BUG 如果遇到未知参数，程序会崩溃，并且不会被计入报错
    parser = argparse.ArgumentParser(description='安通游戏助手')
    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="设置fastapi的IP地址"
    )
    parser.add_argument(
        "--port",
        type=validate_port,
        default=8906,
        help="设置fastapi的监听端口号 (1-65535)"
    )
    parser.add_argument(
        "--log_level",
        type=str,
        default="debug",
        help="设置日志级别 (debug/info/warning/error/fatal)"
    )
    parser.add_argument(
        "--apps",
        nargs="*",  # 关键：允许接收0个或多个值
        default=["all"],
        help="设置启用的应用（多个用空格分隔，无参数时默认全部启用）"
    )

    args = parser.parse_args()

    LOG.debug(f"启动参数：{args}")

    app = FastAPI()

    fastapi_cdn_host.patch_docs(app)  # 修复CDN静态资源加载问题
    app.include_router(hello_router, tags=["welcome"])

    from app.Core import app_core  # 必须导入
    app.mount("/core", app_core)

    # 导入挂载的应用
    from app.AtGameHelper import app_game_helper
    from app.AtGameCutter import app_game_cutter

    apps_map = {
        "AtGameHelper": {"mount_path": "/game_helper", "import": app_game_helper},
        "AtGameCutter": {"mount_path": "/game_cutter", "import": app_game_cutter},
    }

    if "all" in args.apps:
        args.apps = []  # 实际上是去除"all"
        # 全部启用
        for i in apps_map.keys():
            args.apps.append(i)

        print(args.apps)

    mount_perp = []
    for i in args.apps:
        if i in apps_map:
            mount_path = apps_map[i]["mount_path"]
            app.mount(mount_path, apps_map[i]["import"])

    # # 调试挂载是否成功
    from fastapi.routing import Mount
    print("--- Application Routes ---")
    for route in app.routes:
        if isinstance(route, Mount):
            print(
                f"Type: Mount, Path: {route.path}, App: {route.app.__class__.__name__}")
        else:
            # 这是普通的 API 路由
            print(f"Type: Route, Path: {route.path}, Methods: {route.methods}")
    print("--------------------------")

    # # 调试添加中间件来打印POST请求体
    # @app.middleware("http")
    # async def log_request_body(request: Request, call_next):
    #     if request.method == "POST":
    #         # 读取请求体
    #         body = await request.body()
    #         try:
    #             # 尝试解析JSON
    #             body_json = json.loads(body.decode())
    #             LOG.debug(
    #                 f"POST请求体 (JSON): {json.dumps(body_json, ensure_ascii=False)}")
    #         except json.JSONDecodeError:
    #             # 如果不是JSON，直接打印原始数据
    #             LOG.debug(f"POST请求体 (原始): {body.decode()}")
    #         except UnicodeDecodeError:
    #             # 如果是二进制数据或其他编码
    #             LOG.debug(f"POST请求体 (二进制/其他编码): {body}")

    #         # 重新设置body，因为body()方法只能调用一次
    #         async def receive():
    #             return {"type": "http.request", "body": body, "more_body": False}

    #         request._receive = receive

    #     response = await call_next(request)
    #     return response

    # for i in routes.__all__:
    #     app.include_router(i)

except Exception as e:
    LOG.error(f"Error: {e}", exc_info=True)
    msg_bot.send_msg_priority(f"Error: {e}\n{traceback.format_exc()}")


@app.get("/")
def root():
    return {"msg": "[code:200]Hello World"}


def handle_exception(exc_type, exc_value, exc_traceback):
    with open('app.AtGameHelper.log', 'a') as f:
        f.write(f"未捕获的异常:\n")
        traceback.print_exception(exc_type, exc_value, exc_traceback, file=f)
    sys.__excepthook__(exc_type, exc_value, exc_traceback)
    sys.exit(1)


def handle_signal(signum, *args):
    # 构建信号分类信息
    msg = ""
    match signum:
        case 2:
            msg = "signum = 2。可能是SIGINT（Ctrl-C）"
        case 15:
            msg = "signum = 15。可能是SIGTERM（kill）"
        case 21:
            msg = "signum = 21。可能是SIGPIPE（管道破裂）"
        case 22:
            msg = "signum = 22。可能是SIGILL（无效指令）"
        case 31:
            msg = "signum = 31。可能是SIGSYS（无效系统调用）"
        case _:
            msg = f"signum = {signum}。未知信号"

    LOG.fatal(f'程序被信号终止: {msg}')
    exit(0)


LOG.debug("注册常见终止信号")
sys.excepthook = handle_exception
signals = [signal.SIGTERM, signal.SIGINT, signal.SIGABRT, signal.SIGBREAK]
for sig in signals:
    signal.signal(sig, handle_signal)


def main():
    LOG.debug("主程序启动")

    try:
        uvicorn.run(app,
                    host=args.host,
                    port=args.port,
                    log_level=args.log_level,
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
        sys.exit(1)


r""" 调试编译
pyinstaller --clean --hidden-import=uvicorn --hidden-import=h11 --hidden-import=numpy --hidden-import=torch --collect-all numpy --collect-all torch --add-binary="./.conda/Lib/site-packages/keystone/keystone.dll;keystone" --onedir --noconfirm --name at_helper_debug main.py

单个.exe文件
pyinstaller --clean --hidden-import=uvicorn --hidden-import=h11 --hidden-import=numpy --hidden-import=torch --collect-all numpy --collect-all torch --add-binary="./.conda/Lib/site-packages/keystone/keystone.dll;keystone" -F --name --noconfirm at_helper_debug main.py
"""

r"""分发编译

高效编译
pyinstaller --upx-dir "./spec/upx-5.0.2-win64" "./spec/at_helper.spec"

干净编译
pyinstaller --clean --hidden-import=uvicorn --hidden-import=h11 --hidden-import=numpy --hidden-import=torch --collect-all numpy --collect-all torch --add-binary="./.conda/Lib/site-packages/keystone/keystone.dll;keystone" --noconsole --onedir --noconfirm --name at_helper main.py

单个.exe文件 # 启动时间不可接受
pyinstaller --clean --hidden-import=uvicorn --hidden-import=h11 --hidden-import=numpy --hidden-import=torch --collect-all numpy --collect-all torch --add-binary="./.conda/Lib/site-packages/keystone/keystone.dll;keystone" --noconsole -F --noconfirm --name at_helper main.py

"""

if __name__ == '__main__':
    # register_global_handlers(app)
    app.add_middleware(global_middleware.M1FilterRespondMsg)
    app.add_middleware(global_middleware.M0Statistics)
    main()
