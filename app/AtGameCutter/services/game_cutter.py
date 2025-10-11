from pathlib import Path
from lib.base_serv.log import LOG, log_decorator
from app.AtGameCutter.utils.image_recognition import ImageRecognizer
from app.AtGameCutter.utils.input_simulator import InputSimulator

from app.AtGameCutter.models.game_cutter import *

import app.Core.core.config as config
import lib.file_dir_serv.folder_operations as folder_ops
import lib.file_dir_serv.file_operations as file_ops
import lib.base_serv.msg_bot as msg_bot

import time
import sys
import os

from PIL import ImageGrab


def __most_believe_tag(result: dict[str, float]):
    '''
    从 [tag:confidence]的为键值对的字典中获取置信度最高的 tag
    '''
    max_confidence = 0

    for tag, confidence in result.items():
        if confidence > max_confidence:
            max_confidence = confidence
            most_believe_tag = tag

    return most_believe_tag


@log_decorator(__name__)
def begin_game_cut(item: GameCutterModel, respond: GameCutterModelResp):
    def __action_switch(action: Optional[GameCutterAction]):
        # 如果拥有delay字段，则等待delay秒
        if action is None:
            return

        action = action.model_dump()
        if "delay" in i:
            time.sleep(i["delay"])
        # 执行操作
        if i["action_type"] == "keyboard":
            input_sim.key_press(i["action_name"])
        elif i["action_type"] == "mouse" and i["action_name"] == "left_click":
            input_sim.click(x=i["action_coordinate"]
                            [0], y=i["action_coordinate"][1], button='left')
        elif i["action_type"] == "mouse" and i["action_name"] == "right_click":
            input_sim.click(x=i["action_coordinate"]
                            [0], y=i["action_coordinate"][1], button='right')
        elif i["action_type"] == "mouse" and i["action_name"] == "middle_click":
            input_sim.click(x=i["action_coordinate"]
                            [0], y=i["action_coordinate"][1], button='middle')
        elif i["action_type"] == "mouse" and i["action_name"] == "scroll_up":
            input_sim.scroll(clicks=1)
        elif i["action_type"] == "mouse" and i["action_name"] == "scroll_down":
            input_sim.scroll(clicks=-1)
        else:
            LOG.warning(f"未知操作类型 {i['action_type']}")

    # 检查是否存在模型文件
    if getattr(sys, 'frozen', False):
        # FIXME 这个其实应该自行遍历项目中的所有的模型文件，然后放入一个映射字典中，检索字典就可以得到路径了，而非这种写死的路径
        RECOGNIZER_MODEL_PATH = f"{os.path.dirname(sys.executable)}/app/models/recognizer_model"
    else:
        RECOGNIZER_MODEL_PATH = f"{Path(__file__).parent.parent}/app/models/recognizer_model"

    model_file = file_ops.is_file_exist(
        RECOGNIZER_MODEL_PATH, item.recognition_model)

    if not model_file:
        respond.code = 404
        respond.msg = "[code:404]模型文件不存在"
        LOG.error(
            f"[code:404]【游戏切片-服务层】路径{RECOGNIZER_MODEL_PATH}下模型文件 {item.recognition_model} 不存在")
        return respond
    else:
        model_file = model_file[0]

    # 标志位置1
    config.GAME_CUTTER_RUNNING = True

    # 初始化识别器
    recognizer = ImageRecognizer(model_file)
    # 初始化输入模拟器
    input_sim = InputSimulator()

    # 截图
    screenshot_delay = 1  # 秒
    screenshot_count = 0  # 截图计数
    screenshot_count_max = item.timeout / screenshot_delay  # 最大截图计数
    while screenshot_count < screenshot_count_max:
        # 判断是否需要中断
        if config.GAME_CUTTER_INTERRUPT:
            config.GAME_CUTTER_RUNNING = False
            config.GAME_CUTTER_INTERRUPT = False
            LOG.error(
                f"【游戏切片-服务层】[code:409]第{screenshot_count}次之前，被调用中断了接口，提前终止。")
            respond.code = 409
            respond.msg = f"[code:409]第{screenshot_count}次之前，被调用中断了接口，提前终止。"
            respond.perpare = False
            return respond

        screenshot_count += 1
        LOG.debug(f"第{screenshot_count}次推理")

        time.sleep(screenshot_delay)
        screenshot = ImageGrab.grab()

        # 只取置信度最高的结果
        result = recognizer.predict(screenshot)
        result = __most_believe_tag(result)
        LOG.debug(f"识别结果：{result}")

        if result == item.alert_tag:
            LOG.warning(f"警告标签：{result} 附加信息：{item.alert_msg}")

        if result in item.action_queues:
            # 判断是否拥有操作队列
            if item.action_queues[result] == []:
                LOG.debug(f"{result} 操作队列为空")
                continue
            LOG.debug(f"{result} 找到操作队列 {item.action_queues[result]}")

            for i in item.action_queues[result]:
                __action_switch(i)

            # 判断是否为结束标签
            if result == item.finish_tag:
                for i in item.finish_action:
                    __action_switch(i)
                break

        elif result == item.finish_tag:
            # 判断是否为结束标签
            for i in item.finish_action:
                __action_switch(i)
            break
        else:
            LOG.debug(f"未捕获到的标签{result}，跳过")

    if screenshot_count >= screenshot_count_max:
        config.GAME_CUTTER_RUNNING = False
        LOG.error(f"【游戏切片-服务层】[code:408]超时，截图{screenshot_count_max}次仍未完成任务")
        respond.code = 408
        respond.msg = f"[code:408]超时，截图{screenshot_count_max}次仍未完成任务"
        respond.perpare = False
        return respond

    LOG.debug("游戏切片任务完成")
    config.GAME_CUTTER_RUNNING = False
    respond.code = 200
    respond.msg = "[code:200]OK"
    respond.perpare = True
    return respond
