# app/utils/decorators.py

from functools import wraps
import time
import asyncio

# HACK 注意：为了让这个模块更独立，最好将LOG也作为参数传入或采取其他方式
# 但为了简单起见，我们暂时还从原来的地方导入
from lib.base_serv.log import LOG


def timeit(func):
    """
    测量函数执行时间的装饰器。
    同时支持同步和异步函数。
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.perf_counter()

        # 检查并正确调用同步/异步函数
        if asyncio.iscoroutinefunction(func):
            result = await func(*args, **kwargs)
        else:
            result = func(*args, **kwargs)

        end_time = time.perf_counter()
        elapsed = end_time - start_time
        LOG.debug(f"函数 {func.__name__} 执行耗时: {elapsed:.6f} 秒")
        return result
    return wrapper
