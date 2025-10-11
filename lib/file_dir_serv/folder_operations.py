import os
import re
import shutil
from typing import List, Optional, Union, Pattern
from pathlib import Path

from lib.base_serv.log import LOG, log_decorator
from lib.debug_serv.debug_decorators import timeit


@log_decorator("utils.folder_operations")
def create_directory(path: Union[str, Path], exist_ok: bool = True) -> bool:
    """
    在指定路径创建目录

    Args:
        path: 要创建的目录路径
        exist_ok: 如果为True，当目录已存在时不会报错

    Returns:
        bool: 如果目录创建成功或已存在返回True，否则返回False
    """
    try:
        os.makedirs(path, exist_ok=exist_ok)
        LOG.debug(f"目录已创建于 {path}")
        return True
    except Exception as e:
        LOG.error(f"创建目录失败 {path}: {str(e)}")
        return False


@log_decorator("utils.folder_operations")
def delete_directory(path: Union[str, Path], force: bool = False) -> bool:
    """
    删除指定路径的目录

    Args:
        path: 要删除的目录路径
        force: 如果为True，即使目录非空也会删除

    Returns:
        bool: 如果目录删除成功返回True，否则返回False
    """
    try:
        if force:
            shutil.rmtree(path)
        else:
            os.rmdir(path)
        LOG.debug(f"目录已删除于 {path}")
        return True
    except Exception as e:
        LOG.error(f"删除目录失败 {path}: {str(e)}")
        return False


@log_decorator("utils.folder_operations")
def directory_exists(path: Union[str, Path]) -> bool:
    """
    检查指定路径是否存在目录

    Args:
        path: 要检查的路径

    Returns:
        bool: 如果目录存在返回True，否则返回False
    """
    return os.path.isdir(path)


@log_decorator("utils.folder_operations")
def list_directory(
    path: Union[str, Path],
    recursive: bool = False,
    include_files: bool = True,
    include_dirs: bool = True,
    pattern: Union[str, Pattern, None] = None
) -> List[str]:
    """
    列出目录内容

    Args:
        path: 目录路径
        recursive: 如果为True，递归列出所有内容
        include_files: 如果为True，结果中包含文件
        include_dirs: 如果为True，结果中包含目录
        pattern: 可选的正则表达式模式，用于过滤文件名

    Returns:
        list[str]: 文件/目录路径列表
    """
    if not directory_exists(path):
        LOG.warning(f"目录不存在: {path}")
        return []

    result = []
    if recursive:
        for root, dirs, files in os.walk(path):
            if include_dirs:
                result.extend([os.path.join(root, d) for d in dirs])
            if include_files:
                result.extend([os.path.join(root, f) for f in files])
    else:
        with os.scandir(path) as entries:
            for entry in entries:
                if (entry.is_file() and include_files) or (entry.is_dir() and include_dirs):
                    result.append(entry.path)

    if pattern is not None:
        compiled_pattern = re.compile(
            pattern) if isinstance(pattern, str) else pattern
        result = [
            item for item in result
            if compiled_pattern.search(os.path.basename(item))
        ]

    return result


@log_decorator("utils.folder_operations")
def get_directory_size(path: Union[str, Path]) -> Optional[int]:
    """
    获取目录总大小(字节)

    Args:
        path: 目录路径

    Returns:
        Optional[int]: 目录大小(字节)，如果目录不存在返回None
    """
    if not directory_exists(path):
        return None

    total_size = 0
    for dirpath, _, filenames in os.walk(path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            try:
                total_size += os.path.getsize(fp)
            except OSError:
                continue
    return total_size


@log_decorator("utils.folder_operations")
def extract_filename(full_path: Union[str, Path], with_extension: bool = True) -> str:
    """
    从完整路径中提取文件名或目录名

    Args:
        full_path: 完整路径字符串或Path对象
        with_extension: 如果为True返回完整文件名(包含扩展名)，False则去除扩展名

    Returns:
        str: 提取出来的文件名或目录名
    """
    path = Path(full_path)
    name = path.name if path.is_file() else path.parts[-1]

    if not with_extension and path.is_file():
        return name.split('.')[0]
    return name
