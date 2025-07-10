from app.utils.log import LOG, log_decorator

from app.config import MSG_BOT_WEBHOOK_LOW_PRIORITY as LOW_PRIORITY_WEBHOOK
from app.config import MSG_BOT_WEBHOOK_HIGH_PRIORITY as HIGH_PRIORITY_WEBHOOK

from socket import gethostname

import requests
import time

high_priority_peoples = [
    ''
]

msg_queue = []
msg_head = "【游戏助手】"


def __send_msg(msg):
    body = {"msg_type": "text", "content": {"text": f"{msg}"}}
    response = requests.post(LOW_PRIORITY_WEBHOOK, json=body)
    return response


def __send_msg_priority(msg):
    body = {"msg_type": "text", "content": {"text": f"{msg}"}}
    response = requests.post(HIGH_PRIORITY_WEBHOOK, json=body)
    return response


def queue_send(quantity: int = 0):
    '''
    # BUG 这个实现逻辑错误了，应该是一次性将多条消息整合成一条发送，而不是逐条发送
    发送消息函数
    :param quantity: 发送数量，默认为0，小于等于0时，表示全部发送，大于0时，发送数量为quantity
    :return None
    '''
    if quantity <= 0:
        quantity = len(msg_queue)
    else:
        quantity = min(quantity, len(msg_queue))
        # 防止数量大于队列长度 HACK 这里应当报警

    while quantity:
        quantity -= 1
        __send_msg(msg_queue.pop(0))


def queue_append(msg, priority=False):
    # 添加消息到队列
    msg_queue.append(f"{msg_head}{msg}")


def send_msg(msg):
    # 快速发送一条消息
    __send_msg(f"{msg_head}{msg}")


def send_msg_priority(msg):
    # 快速发送一条高优先级消息
    __send_msg_priority(f"{msg_head} <at user_id=\"all\"> 所有人 </at> {msg}")


send_msg(f"{time.asctime()} 客服丰川祥子很不高兴为您服务。当前启用机器为{gethostname()}。")
