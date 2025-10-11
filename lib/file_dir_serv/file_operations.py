from lib.base_serv.log import LOG, log_decorator


@log_decorator(__name__)
def is_file_exist(path, file_name, has_ext=True):
    """
    判断文件是否在在指定路径下

    Args:
        path (Union[Path, str]) : 指定路径
        file_name (str) : 文件名
        has_ext (bool, optional) : 文件是否带扩展名. Defaults to True.
    Returns:
        Optional[list[str]]: 文件完整路径 | None
    """
    from pathlib import Path
    path = Path(path) if not isinstance(path, Path) else path
    target_file = path / file_name

    if not has_ext:
        # 如果没有扩展名，查找所有匹配前缀的文件
        files = [str(f) for f in path.glob(f"{file_name}.*") if f.is_file()]
        return files if files else None

    return [str(target_file)] if target_file.exists() else None
