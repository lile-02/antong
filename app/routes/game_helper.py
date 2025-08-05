from fastapi import APIRouter, HTTPException
from sympy import E

import app.utils.memory as memory

from app.models.game_helper import *
from app.models.trans_param import TransParam
from app.config import *

from app.utils.log import LOG, log_decorator


import app.services.game_helper as game_helper

LOG.debug("game_helper 路由初始化")


router = APIRouter(prefix="/game_helper", tags=["game_helper"])


@log_decorator(__name__)
@router.post("/injection", response_model=GamehelperRespond)
def code_injection(request: GamehelperRequest):
    """
    接收游戏修改请求，并根据配置分发到相应的服务。
    """
    respond = GamehelperRespond(
        code=500, id=request.id, msg="Internal Server Error", state=-1)

    is_compat = False

    try:
        # --- 配置查找阶段 ---
        if TRANS_PARAM.get(request.token) is None:
            """ 
            # FIXME
            如果没找到token，除了抛出异常外，还应该尝试从整个配置中查找这个修改项。
            因为有一种可能，这次游戏收到了透传，但是token发错了，导致不匹配。
            """
            # <-- 取消以下(上)块注释开启兼容模式001（检索字段查找所有需要取消的地方） -->
            is_compat = True
            # # if request.token == 'default':
            try:
                LOG.warning(f"兼容旧配置模式")
                if request.process_id == 0:
                    request.process_id = memory.get_process_id(
                        request.process_name)
                modifier_config = ModeInjection.model_validate(
                    request.model_dump())
            except Exception as e:
                # <-- 取消以下(上)块注释开启兼容模式001（检索字段查找所有需要取消的地方） -->

                raise HTTPException(
                    status_code=404, detail=f"Token '{request.token}' not found.")

            # <-- 取消以下(上)块注释开启兼容模式001（检索字段查找所有需要取消的地方） -->
        if not is_compat:
            # <-- 取消以下(上)块注释开启兼容模式001（检索字段查找所有需要取消的地方） -->

            trans: TransParam = TRANS_PARAM[request.token]
            if trans.gamehelper_config is None:
                raise HTTPException(
                    status_code=404, detail=f"No gamehelper_config found for token '{request.token}'.")
            gamehelper_config: dict = trans.gamehelper_config

        # <-- 取消以下(上)块注释开启兼容模式001（检索字段查找所有需要取消的地方） -->
        if not is_compat:
            # <-- 取消以下(上)块注释开启兼容模式001（检索字段查找所有需要取消的地方） -->

            modifier_config: dict = gamehelper_config.get(
                "modifications").get(request.id)
        if not modifier_config:
            raise HTTPException(
                status_code=404, detail=f"ID {request.id} not found for the given token: {request.token}.")

        # --- 使用 Pydantic 解析和验证 modifier ---
        # Pydantic 会根据 "mode" 字段自动选择 ModeInjection 或 ModeMemoryOperation
        # 如果字段缺失或类型错误，会自动抛出验证异常，被外层 try-except 捕获
        if modifier_config.get("mode") is None:
            LOG.warning(f"{request.id} 缺少 mode 字段，将使用默认值 1")
            modifier_config["mode"] = 1  # INFO 这是为了兼容旧版的配置，不可以删除

        modifier_obj: ModeInjection | ModeMemoryOperation
        if modifier_config["mode"] == 1:
            modifier_obj = ModeInjection.model_validate(modifier_config)
        elif modifier_config["mode"] == 2:
            modifier_obj = ModeMemoryOperation.model_validate(modifier_config)
        else:
            raise HTTPException(
                status_code=422, detail=f"Invalid mode: {modifier_config.get('mode')}")

        # 覆盖回去，不然reg字段存不下来

            # <-- 取消以下(上)块注释开启兼容模式001（检索字段查找所有需要取消的地方） -->
        if not is_compat:
            # <-- 取消以下(上)块注释开启兼容模式001（检索字段查找所有需要取消的地方） -->

            gamehelper_config["modifications"][request.id] = modifier_obj
        # --- 业务逻辑分发阶段 ---
            LOG.debug(
                f"id调度请求: {request.id} . 模式: {modifier_config['mode']}")

        if isinstance(modifier_obj, ModeInjection):
            # <-- 取消以下(上)块注释开启兼容模式001（检索字段查找所有需要取消的地方） -->
            if not is_compat:
                # <-- 取消以下(上)块注释开启兼容模式001（检索字段查找所有需要取消的地方） -->
                if gamehelper_config["bit"] == "64":
                    bit_64 = True
                elif gamehelper_config["bit"] == "32":
                    bit_64 = False
                else:
                    raise HTTPException(
                        status_code=422, detail=f"Invalid bit: {gamehelper_config['bit']}")
                    # <-- 取消以下(上)块注释开启兼容模式001（检索字段查找所有需要取消的地方） -->
            else:
                bit_64 = True if request.bit == "64" else False
                # <-- 取消以下(上)块注释开启兼容模式001（检索字段查找所有需要取消的地方） -->

            game_helper.code_injection(
                request.process_id, modifier_obj, respond, bit_64)

        elif isinstance(modifier_obj, ModeMemoryOperation):
            # result = game_helper.memory_operation(
            #     modifier_obj)
            pass

        # if respond.code == 200:
        #     LOG.info(f"Request for id '{request.id}' processed successfully.")

    # Pydantic 验证失败会触发这个
    except ValueError as e:
        LOG.warning(f"Validation failed for request {request.id} : {e}")
        # FastAPI 会自动处理 Pydantic 的 ValidationError，通常无需手动捕获
        # 这里只为记录日志，然后重新抛出为 HTTP 异常
        raise HTTPException(status_code=422, detail=str(e))

    # 捕获我们自己抛出的 HTTP 异常（如 404 Not Found）
    except HTTPException as e:
        LOG.error(f"HTTPException occurred: {e}")
        # 直接向上抛出，让 FastAPI 处理
        raise e

    # 捕获所有其他意外错误
    except Exception as e:
        LOG.error(
            f"An unexpected error occurred while processing id '{request.id}': {e}", exc_info=True)
        # 返回一个通用的服务器错误响应
        raise HTTPException(
            status_code=500, detail="An internal server error occurred.")

    return respond


LOG.debug("game_helper 路由初始化完成")
