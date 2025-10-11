from lib.base_serv.log import LOG, log_decorator

from app.Core.models.trans_param import *
from app.Core.core.exceptions import TransParamInitError


@log_decorator(__name__)
def init(trans_param_obj: TransParam):
    '''
    检查收到的透传参数，并根据不同的参数分类分别进行初始化。
    注意，因为有多个配置，因此一个报错不会导致其他的配置无法初始化，但仍然会抛出异常。

    Args:
        trans_param_obj (TransParam): 透传参数对象

    Returns:
        bool: 初始化全部成功返回True。失败返回False,并在日志中记录下来。
    '''

    except_list = []  # 记录初始化失败的配置名

    if trans_param_obj.get("gamehelper_config") is not None:
        try:
            # 强制转成dict
            gamehelper_config = dict(trans_param_obj.get("gamehelper_config"))

            __param_game_helper(gamehelper_config)
        except Exception as e:
            except_list.append(f"gamehelper_config:{e}")

    if except_list:
        LOG.error(f"初始化失败的配置：{except_list}")
        return False
    else:
        return True


@log_decorator(__name__)
def __param_game_helper(gamehelper_config: Optional[Union[Dict[str, Any], str]]):
    LOG.debug(f"gamehelper_config: {gamehelper_config}")
