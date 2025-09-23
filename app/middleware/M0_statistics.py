from fastapi import HTTPException

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.utils.log import LOG

import json
import time


class M0Statistics(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # --- 这是 "请求" 阶段 ---
        # 在这里，请求正流向你的应用
        # 你可以做一些事情，比如记录请求信息

        # 请求进入时，在 state 中存入开始时间
        request.state.start_time = time.time()

        # 从请求流中读取body数据
        body_bytes = await request.body()

        if body_bytes:
            try:
                body_json = json.loads(body_bytes.decode())
            except json.JSONDecodeError:
                LOG.error(f"Invalid JSON body,{body_bytes}")
                raise HTTPException(
                    status_code=400, detail="Invalid JSON body")

        # 为此次请求打上时间戳
        # request["statistics_start_time"] = time.time()

        # INFO 这个调用至关重要！
        # `await call_next(request)` 将请求传递给下一个处理单元
        # (可能是另一个中间件，也可能是你的路由函数)
        # 它会暂停在这里，直到你的路由函数执行完毕并返回一个响应
        # 创建一个新的 scope，用于将 body 放回去，这样，之后就能读取到 body 了
        async def receive():
            return {"type": "http.request", "body": body_bytes, "more_body": False}
        new_request = Request(scope=request.scope, receive=receive)
        response = await call_next(new_request)

        # --- 这是 "响应" 阶段 ---
        # 当代码执行到这里时，`response` 变量已经包含了
        # 你的路由函数生成的原始响应对象。
        # 这里就是你施展魔法，修改响应的地方！

        # 剔除掉所有含 statistics_ 前缀的字段，并且上报日志服务器

        # 响应返回前，从 state 中取出开始时间，计算耗时
        process_time = time.time() - request.state.start_time
        LOG.info(
            f"Request {request.url.path} processed in {process_time:.3f}s")

        return response
