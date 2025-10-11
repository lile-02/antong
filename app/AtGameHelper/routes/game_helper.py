import copy

from fastapi import APIRouter, HTTPException

import app.AtGameHelper.utils.memory as memory

from app.AtGameHelper.models.game_helper import *
from app.Core.models.trans_param import TransParam

from lib.base_serv.log import LOG  # , log_decorator

import app.Core.core.config as config
import app.AtGameHelper.services.game_helper as game_helper

LOG.debug("game_helper 路由初始化")


router = APIRouter(prefix="/game_helper", tags=["game_helper"])


@router.post("/injection", response_model=GamehelperRespond)
# @log_decorator(__name__)  # FIXME 这里改成用fastapi自带的dependecy注入
def code_injection(request: GamehelperRequest):
    """
    # BUG 由于缺少中间件，对输入判断比较严格
    接收游戏修改请求，并根据配置分发到相应的服务。
    """
    # LOG.debug(f"接收到的请求体：\n{request.model_dump_json()}")

    respond = GamehelperRespond(
        code=500, id=request.id, msg="[code:500]Internal Server Error", state=-1)

    is_compat = False  # 兼容模式

    try:
        # --- 配置查找阶段 ---
        if config.TRANS_PARAM.get(request.token) is None:
            """
            # FIXME
            如果没找到token，除了抛出异常外，还应该尝试从整个配置中查找这个修改项。
            因为有一种可能，这次游戏收到了透传，但是token发错了，导致不匹配。
            """
            LOG.warning(
                f"Token '{request.token}' not found in config.(检查一下透传参数有没有到？)")
            is_compat = True
            # # if request.token == 'default':
            try:
                LOG.warning(f"兼容旧配置模式")

                # 尝试两种验证模式
                # BUG 不能使用这种模式，而是应该直接遍历所有的修改项，然后去寻找和修改项ID匹配的
                # 因为有一种可能，透传参数没有
                modifier_config = ModeInjection.model_validate(
                    request.model_dump())
            except Exception as e:
                LOG.error(f"旧版兼容ModeInjection格式错误: {e}")
                try:
                    modifier_config = ModeMemoryOperation.model_validate(
                        request.model_dump())
                except Exception as e:
                    LOG.error(f"旧版兼容ModeMemoryOperation格式错误: {e}")
                    raise HTTPException(
                        status_code=404,
                        detail=f"Token '{request.token}' not found and config validation failed.\nInput config = {request.model_dump()}\n {str(e)}")

        if not is_compat:
            trans: TransParam = config.TRANS_PARAM[request.token]
            if trans.gamehelper_config is None:
                raise HTTPException(
                    status_code=404, detail=f"No gamehelper_config found for token '{request.token}'.")
            gamehelper_config: dict = trans.gamehelper_config

            modifier_config: dict = gamehelper_config.get(
                "modifications").get(request.id)  # PERF  modifications 是写死的 ，应该考虑兼容性更好的方式
            if modifier_config is None:
                raise HTTPException(
                    status_code=404, detail=f"ID {request.id} not found.")

            LOG.debug(f"不管什么情况，每次都得尝试自动获取进程ID")
            try:
                request.process_id = memory.get_process_id(
                    gamehelper_config.get("process_name"))
            except Exception as e:
                raise HTTPException(
                    status_code=500, detail=f"Failed to get process id: {str(e)}")

        if not modifier_config:
            raise HTTPException(
                status_code=404, detail=f"ID {request.id} not found for the given token: {request.token}.")

        # --- 使用 Pydantic 解析和验证 modifier ---
        # Pydantic 会根据 "mode" 字段自动选择 ModeInjection 或 ModeMemoryOperation
        # 如果字段缺失或类型错误，会自动抛出验证异常，被外层 try-except 捕获
        if modifier_config.get("mode") is None:
            LOG.warning(f"{request.id} 缺少 mode 字段，将使用默认值 1")
            modifier_config["mode"] = 1  # INFO 这是为了兼容旧版的配置，不可以删除

        # 判断是不是字典类型，就能确定是不是第一次启用这个修改项。
        # 这是因为启用修改项会把这个修改项给实例化成数据模型，并覆写回去。
        flag_first_time = isinstance(modifier_config, dict)

        # 将修改项实例化为一个具体的对象
        match modifier_config["mode"]:
            case 1:  # 代码注入模式
                modifier_obj = ModeInjection.model_validate(modifier_config)
            case 2:  # 内存修改模式
                modifier_obj = ModeMemoryOperation.model_validate(
                    modifier_config)
            case 3:  # TODO 复合模式(一次执行多个修改项)
                modifier_obj = ModeComposite.model_validate(modifier_config)
            case _:
                raise HTTPException(
                    status_code=422, detail=f"Invalid mode: {modifier_config.get('mode')}")

        # 覆盖回去，不然reg字段存不下来

        if not is_compat:

            gamehelper_config["modifications"][request.id] = modifier_obj

            if gamehelper_config["bit"] == "64":
                bit_64 = True
            elif gamehelper_config["bit"] == "32":
                bit_64 = False
            else:
                raise HTTPException(
                    status_code=422, detail=f"Invalid bit: {gamehelper_config['bit']}")
        else:
            bit_64 = True if request.bit == "64" else False

        # --- 业务逻辑分发阶段 ---
        LOG.debug(
            f"id调度请求: {request.id} . 模式: {modifier_config['mode']}")

        # 如果没有 指针集，就注册一个
        if gamehelper_config.get("ptr_dict") is None:
            gamehelper_config["ptr_dict"] = {}

        ptr_dict = gamehelper_config["ptr_dict"]

        mode_map = {
            1: game_helper.code_injection,
            2: game_helper.memory_modify,
        }
        func = mode_map.get(modifier_obj.mode)

        if func is None:
            match modifier_obj.mode:
                case 3:  # 复合模式(一次执行多个修改项)
                    fail_count_list = []
                    state_list = []
                    for i in range(len(modifier_obj.modifier_array)):
                        sub_modifier = modifier_obj.modifier_array[i]
                        sub_request = copy.deepcopy(request)
                        sub_request.id = sub_modifier
                        sub_respond = code_injection(sub_request)
                        if sub_respond.code != 200:
                            fail_count_list.append(i)

                        state_list.append(sub_respond.state)

                    if fail_count_list:

                        fail_count_list = [
                            modifier_obj.modifier_array[x] for x in fail_count_list]
                        LOG.error(
                            f"[code:000]【游戏修改器-复合模式-路由层】部分内容修改失败: {fail_count_list}")
                        respond.code = 000
                        respond.msg = f"[code:000]部分内容修改失败"
                    else:
                        respond.code = 200
                        respond.msg = "[code:200]复合模式 All modifications succeeded."

                        # 检定全0或全1，表示全部开启或全部关闭，如果参差不齐，就说明有问题
                        if state_list.count(1) == len(state_list):
                            respond.state = 1
                        elif state_list.count(0) == len(state_list):
                            respond.state = 0
                        else:
                            LOG.error(f"[code:000]【游戏修改器-复合模式-路由层】部分修改项状态不一致")
                            respond.code = 000
                            respond.msg = "[code:000]部分内容修改失败"
                            respond.state = -1

                case _:
                    raise HTTPException(
                        status_code=422, detail=f"Invalid mode: {modifier_obj.mode}")
        else:
            func(request.process_id, modifier_obj, respond, bit_64)

        # match modifier_obj.mode:
        #     case 1:  # 代码注入模式
        #         game_helper.code_injection(
        #             request.process_id, modifier_obj, respond, bit_64, ptr_dict)
        #     case 2:  # 内存修改模式
        #         game_helper.memory_modify(
        #             request.process_id, modifier_obj, respond, bit_64, ptr_dict)

    # Pydantic 验证失败会触发这个
    except ValueError as e:
        LOG.error(
            f"【游戏修改器-路由层】[code:422]Validation failed for request {request.id} : {e}")
        # FastAPI 会自动处理 Pydantic 的 ValidationError，通常无需手动捕获
        respond.code = 422
        respond.msg = "[code:422]参数验证失败"

    # 捕获我们自己抛出的 HTTP 异常（如 404 Not Found）
    except HTTPException as e:
        LOG.error(
            f"【游戏修改器-路由层】[code:{e.status_code}]HTTPException occurred: {e}")
        respond.code = e.status_code
        respond.msg = f"[code:{e.status_code}]{e.detail}"

    # 捕获所有其他意外错误
    except Exception as e:
        LOG.error(
            f"【游戏修改器-路由层】[code:500]An unexpected error occurred while processing id '{request.id}': {e}", exc_info=True)
        respond.code = 500
        respond.msg = "[code:500]An internal server error occurred."

    return respond

# TODO 清理缓存的接口


LOG.debug("game_helper 路由初始化完成")
