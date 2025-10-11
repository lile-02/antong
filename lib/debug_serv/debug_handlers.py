import json
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from lib.base_serv.log import LOG


async def _validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    捕获 RequestValidationError 异常，记录详细的请求体和错误信息。
    """
    LOG.error(f"捕获到请求体验证错误 (422): {exc.errors()}")

    try:
        raw_body = await request.json()
        LOG.error(
            f"导致错误的原始请求体 (JSON): \n{json.dumps(raw_body, indent=2, ensure_ascii=False)}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        raw_body_bytes = await request.body()
        LOG.error(
            f"导致错误的原始请求体 (Raw Bytes, 非JSON): \n{raw_body_bytes.decode(errors='ignore')}")

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "code": 422,
            "msg": "请求参数验证失败，请检查您的数据格式。",
            "detail": exc.errors(),
        },
    )


def register_global_handlers(app: FastAPI) -> None:
    """
    将所有自定义的全局处理器注册到 FastAPI 应用实例。

    Args:
        app: FastAPI 应用实例。
    Returns:
        None.
    """
    app.add_exception_handler(RequestValidationError,
                              _validation_exception_handler)
    LOG.info("已成功注册 [请求体验证错误] 全局处理器。")
