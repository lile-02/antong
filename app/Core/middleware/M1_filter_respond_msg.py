from fastapi import HTTPException

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from lib.base_serv.log import LOG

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
        LOG.debug(f"进入M1层")
        response = await call_next(request)

        # 检查1: 如果不是JSON响应，直接返回，避免不必要的操作
        # 注意: 流式响应可能没有Content-Type，或者在迭代后才确定
        original_content_type = response.headers.get("Content-Type", "")
        if "application/json" not in original_content_type:
            LOG.debug(f"【过滤respond msg】响应体不是json格式:{original_content_type}")
            return response
        LOG.debug(f"【过滤respond msg】响应体格式:{original_content_type}")

        # 检查2: 如果是流式响应，我们需要先把它完整读出来
        # 这是处理 StreamingResponse 的关键
        response_body_chunks = [chunk async for chunk in response.body_iterator]
        original_body = b"".join(response_body_chunks)
        LOG.debug(f"【过滤respond msg】原始响应体:{original_body}")

        # 如果原始body为空，也直接返回
        if not original_body:
            LOG.debug("【过滤respond msg】响应体为空")
            # 需要用原始响应的参数创建一个新的空响应，因为流已经被消耗
            return Response(
                content=b'',
                status_code=response.status_code,
                headers=dict(response.headers)
            )

        try:
            # 解析JSON响应体
            response_body = json.loads(original_body)
        except json.JSONDecodeError:
            LOG.error(f"【过滤respond msg】响应体不是json格式:{original_body}")
            # 同样，因为流已消耗，需要返回一个新响应
            return Response(
                content=original_body,
                status_code=response.status_code,
                headers=dict(response.headers)
            )

        pattern = r'[\[【]code[:：](\S*?)[\]】]'  # 正则表达式
        # 处理msg字段
        msg = response_body.get("msg")

        if msg is not None:
            LOG.debug(f"【过滤respond msg】收到原始:{msg}")
            # 处理消息，用正则从msg中提取出error code

            match = re.search(pattern, msg)
        else:
            # 直接对整个响应体进行处理
            match = re.search(pattern, json.dumps(response_body))

        code = None
        if match is None:
            # 尝试读取 code 字段,因为有可能是 msg 里没有这个结构
            code = response_body.get("code")
            if code is not None:
                LOG.debug(f"【过滤respond msg】收到原始code:{code}")
                if msg is not None:
                    # 添加到msg开头
                    response_body["msg"] = f"[code:{code}] {msg}"

        if match or code:
            if code is None:
                code = match.group(1)

            LOG.debug(f"【过滤respond msg】捕获到error code:{code}")

            # 使用字典映射处理错误码
            code_config = self.ERROR_CODE_MAPPING.get(
                code, self.DEFAULT_ACTION)

            if code_config["action"] == "keep":
                LOG.debug(f"【过滤respond msg】保留原msg:{msg}")
                pass
            elif code_config["action"] == "modify":
                # 修改msg
                response_body["msg"] = code_config.get("new_msg", msg)
                LOG.debug(f"【过滤respond msg】修改后的msg:{response_body['msg']}")
        else:
            # 无错误码标记时的默认处理
            response_body["msg"] = self.DEFAULT_ACTION["new_msg"]
            LOG.debug(f"【过滤respond msg】未捕获到error code 标记")

        # 序列化修改后的响应体
        new_body = json.dumps(response_body).encode("utf-8")
        # 复制原始头信息
        new_headers = dict(response.headers)

        # 移除所有与响应体内容相关的头信息，因为它们将由新的Response对象重新计算
        # HTTP头是大小写不敏感的，所以用小写来pop
        new_headers.pop('content-length', None)
        new_headers.pop('content-encoding', None)
        new_headers.pop('transfer-encoding', None)

        # 使用清理过的头信息和新的响应体创建最终的响应
        LOG.debug("离开M1层")
        return Response(
            content=new_body,
            status_code=response.status_code,
            headers=new_headers,  # 使用清理后的头信息
            media_type="application/json"
        )
