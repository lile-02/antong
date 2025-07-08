from app.utils.log import LOG, log_decorator
import time
from functools import wraps

PROGRAM_START_TIME = time.time()  # 程序开始时间戳


def timeit(func):
    """测量函数执行时间的装饰器

    Args:
        func: 被装饰的函数

    Returns:
        wrapper: 包装后的函数
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.perf_counter()
        result = func(*args, **kwargs)
        end_time = time.perf_counter()
        elapsed = end_time - start_time
        LOG.debug(f"函数执行耗时: {elapsed:.6f} 秒")
        return result
    return wrapper
