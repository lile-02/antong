
# import threading

# from lib.trainer_pack.pvz import Server
# from lib.log import *


# if __name__ == '__main__':
#     # 启动socket服务
#     server = Server()
    
#     LOG.info(f"""
#           启动socket
#           地址:{server.address()}
#           超时时间：{server.socket.gettimeout()}
#           """)
    
#     # 启动监听线程
#     listen_thread = threading.Thread(target=server.handle_listen, args=())
#     listen_thread.start()


# from typing import Union

# from fastapi import FastAPI

# import os
# from fastapi import FastAPI
# from fastapi.openapi.docs import (
#     get_redoc_html,
#     get_swagger_ui_html,
#     get_swagger_ui_oauth2_redirect_html,
# )
# from fastapi.staticfiles import StaticFiles

# # app对象
# app = FastAPI(
#     docs_url=None,
#     redoc_url=None,
#     openapi_version="3.0.0"
# )


# # 静态文件位置
# static_dir = os.path.dirname(os.path.abspath(__file__))
# app.mount("/static", StaticFiles(directory=f"{static_dir}/static"), name="static")


# @app.get("/docs", include_in_schema=False)
# async def custom_swagger_ui_html():
#     return get_swagger_ui_html(
#         openapi_url=app.openapi_url,
#         title=app.title + " - Swagger UI",
#         oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
#         swagger_js_url="/static/swagger-ui/swagger-ui-bundle.js",
#         swagger_css_url="/static/swagger-ui/swagger-ui.css",
#     )


# @app.get(app.swagger_ui_oauth2_redirect_url, include_in_schema=False)
# async def swagger_ui_redirect():
#     return get_swagger_ui_oauth2_redirect_html()


# @app.get("/redoc", include_in_schema=False)
# async def redoc_html():
#     return get_redoc_html(
#         openapi_url=app.openapi_url,
#         title=app.title + " - ReDoc",
#         redoc_js_url="/static/redoc/redoc.standalone.js",
#     )


# @app.get("/")
# def read_root():
#     return {"Hello": "World"}


# @app.get("/items/{item_id}")
# def read_item(item_id: int, q: Union[str, None] = None):
#     return {"item_id": item_id, "q": q}


# if __name__ == '__main__':
#     import uvicorn
#     uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

if __name__ == '__main__':
    pass