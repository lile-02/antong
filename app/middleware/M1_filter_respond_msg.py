from fastapi import HTTPException

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.utils.log import LOG

import json
import re


class M1FilterRespondMsg(BaseHTTPMiddleware):
    ERROR_CODE_MAPPING = {
        "000": {"action": "keep", "description": "未定义/临时定义的错误码，保留原msg输出"},
        "200": {"action": "keep", "description": "成功状态，保留原msg"},
        "202": {"action": "keep", "description": "已接受处理，保留原msg"},
        "400": {"action": "modify", "new_msg": "客户端请求错误 [code:400]"},
        "404": {"action": "modify", "new_msg": "请求的资源不存在 [code:404]"},
        "408": {"action": "modify", "new_msg": "请求超时 [code:408]"},
        "409": {"action": "modify", "new_msg": "请求执行中，被强制终止 [code:409]"},
        "413": {"action": "modify", "new_msg": "请求实体过大 [code:413]"},
        "422": {"action": "modify", "new_msg": "参数验证失败 [code:422]"},
        "500": {"action": "modify", "new_msg": "服务端内部错误 [code:500]"},
        "520": {"action": "modify", "new_msg": "未知错误/意外的响应 [code:520]"}
    }
    DEFAULT_ACTION = {
        "action": "modify",
        "new_msg": "未捕获到[code:***]标记，此msg内容已经被过滤"
    }

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:

        response = await call_next(request)

        # 获取原始响应体
        original_body = await response.body()
        original_content_type = response.headers.get("Content-Type", "")

        # 仅处理JSON响应
        if "application/json" not in original_content_type:
            return response

        try:
            # 解析JSON响应体
            response_body = json.loads(original_body)
        except json.JSONDecodeError:
            LOG.error(f"【过滤respond msg】响应体不是json格式:{original_body}")
            return response

        # 处理msg字段
        msg = response_body.get("msg")
        if msg is not None:
            LOG.debug(f"【过滤respond msg】收到原始:{msg}")
            # 处理消息，用正则从msg中提取出error code
            pattern = r'[\[【]code[:：](\S*?)[\]】]'

            match = re.search(pattern, msg)
            if match:
                code = match.group(1)
                LOG.debug(f"【过滤respond msg】捕获到error code:{code}")

                # 使用字典映射处理错误码
                code_config = self.ERROR_CODE_MAPPING.get(
                    code, self.DEFAULT_ACTION)

                if code_config["action"] == "keep":
                    # 保持原msg
                    pass
                elif code_config["action"] == "modify":
                    # 修改msg
                    response_body["msg"] = code_config.get("new_msg", msg)
                    LOG.debug(f"【过滤respond msg】修改后的msg:{response_body['msg']}")
            else:
                # 无错误码标记时的默认处理
                response_body["msg"] = self.DEFAULT_ACTION["new_msg"]

        # 序列化修改后的响应体
        new_body = json.dumps(response_body).encode("utf-8")
        # 更新响应体和Content-Length
        response.body = new_body
        response.headers["Content-Length"] = str(len(new_body))

        return response
