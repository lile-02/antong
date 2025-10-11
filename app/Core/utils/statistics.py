'''
提交到 Elasticsearch 的工具类
已经将账号和密码写死到代码中
用法：
1. 实例化 shared_obj = SubmitterDataSharedFields(...)
2. 以参数 shared_obj 实例化其他类，如 obj = SubmitterDataSwitchStatusHistory(...)
3. 实例化 submitter = ElasticsearchSubmitter(...)
4. 调用相关方法，传入实例化的对象，如 submitter.submit_single(obj)
'''

import datetime
import requests
from typing import List, Dict, Any, Optional, Tuple, Union, NewType, TypeVar
from dataclasses import dataclass
from lib.base_serv.log import log_decorator

UnixTime = NewType('UnixTime', float)  # 类型提示

# 定义共享字段基类（支持泛型）


@dataclass
class SharedFields:
    pass


# 创建通用的属性代理基类
T = TypeVar('T', bound=SharedFields)


class SharedFieldsProxy:
    __slots__ = ('_shared', '_data')  # 内存优化

    def __init__(self, shared_fields: T, **kwargs):
        super().__setattr__('_shared', shared_fields)
        super().__setattr__('_data', kwargs)

    # 字典合并方法
    @log_decorator("utils.statistics.SharedFieldsProxy")
    def update(self, update_dict: Dict[str, Any]) -> None:
        """合并外部字典到当前对象"""
        for key, value in update_dict.items():
            # 使用setattr实现动态属性设置
            setattr(self, key, value)

    # JSON序列化支持
    @log_decorator("utils.statistics.SharedFieldsProxy")
    def to_dict(self) -> dict:
        result = {}
        # 添加共享字段属性
        if hasattr(self._shared, '__dict__'):
            result.update(self._shared.__dict__)
        # 添加动态属性
        result.update(self._data)
        return result

    # 属性访问逻辑
    def __getattr__(self, name: str) -> Any:
        if name in self._shared.__dict__:  # 优先访问共享字段
            return getattr(self._shared, name)
        try:
            return self._data[name]  # 次优先访问动态属性
        except KeyError:
            return super().__getattribute__(name)  # 最后访问类属性

    # 属性设置逻辑
    def __setattr__(self, name: str, value: Any) -> None:
        if name in ['_shared', '_data']:  # 保护关键属性
            super().__setattr__(name, value)
        elif name in self._shared.__dataclass_fields__:  # 更新共享字段
            setattr(self._shared, name, value)
        else:
            self._data[name] = value  # 更新动态属性


@dataclass
class SubmitterDataSharedFields:
    '''这是salt设计
    因为这些是必须字段，所以必须先实例这个类，然后再实例其他类

    Args:
        timestame: UnixTime  # 时间戳
        type: str  # 日志级别 debug -> info -> warning  -> error -> critical
        eventType: str  # 事件类型 240 = 此次游戏统计数据相关 241 = 报错相关
        eventName: str  # 事件名称
    '''
    timestame: UnixTime
    type: str
    eventType: str
    eventName: str


class SubmitterDataSwitchStatusHistory(SharedFieldsProxy):
    """
    分类：状态改变
    每次状态变化生成一次时间做索引 ，可以批量提交， 可以每次变化时提交
    """

    def __init__(self, shared_fields: SubmitterDataSharedFields, uuid: str, details: str = "", **kwargs):
        super().__init__(shared_fields, **kwargs)
        self.uuid: str = uuid  # 唯一标识符
        self.details: str = details  # 详情
        # INFO 数据类（Dataclass） + 组合模式 实现多个对象共用属性
        # 再加上 属性代理 ,简化调用 obj.shared.timestame -> obj.timestame
        # 因此，下面的这行就被注释掉了
        # self.shared = shared_fields


class ElasticsearchSubmitter:
    """
    一个用于向 Elasticsearch 提交文档的工具类。
    它会自动根据当前日期构建索引名称，格式为 'filebeat-${type}-${YYYY-MM-DD}'。
    """

    def __init__(self, base_url: str = "https://es.everylinks.com", auth: Optional[Tuple[str, str]] = ("elastic", "3agame@es+123"), timeout: int = 10):
        """
        初始化提交器。

        :param base_url: Elasticsearch 服务器的基础 URL (例如 "https://es.everylinks.com")。
        :param auth: 可选的认证元组 (username, password)。
        :param timeout: 请求超时时间（秒）。
        """
        if base_url.endswith('/'):
            # 确保 URL 末尾没有斜杠，以避免构建 URL 时出现双斜杠
            self.base_url = base_url[:-1]
        else:
            self.base_url = base_url

        self.auth = auth
        self.timeout = timeout

    @staticmethod
    def _get_current_date_str() -> str:
        """
        获取当前日期并格式化为 'YYYY-MM-DD' 字符串。
        这是一个静态方法，因为它不依赖于任何实例状态。
        """
        return datetime.date.today().strftime('%Y-%m-%d')

    def _build_index_name(self, document_obj: Any) -> str:
        """
        根据文档类型和当前日期构建完整的索引名称。
        """
        match document_obj:
            case SubmitterDataSwitchStatusHistory():
                doc_type = "switch_status_history"
            case _:
                raise TypeError("不支持的文档类型")

        date_str = self._get_current_date_str()
        return f"/filebeat/{doc_type}-{date_str}"

    @log_decorator("utils.statistics.ElasticsearchSubmitter")
    def submit_single(self, document_obj: Union[SubmitterDataSwitchStatusHistory]) -> Dict[str, Any]:
        """
        向 Elasticsearch 提交单个文档。

        :param document_obj: 要提交的文档内容 (一个构建的对象)。
        :return: Elasticsearch 的响应内容 (字典)。
        :raises requests.exceptions.RequestException: 如果发生网络错误或 HTTP 错误状态码。
        """

        index_name = self._build_index_name(document_obj)
        url = f"{self.base_url}/{index_name}/_doc/"

        headers = {'Content-Type': 'application/json'}

        response = requests.post(
            url,
            headers=headers,
            json=document_obj.to_dict(),  # 因为继承了字典类型，所以可以直接用
            auth=self.auth,
            timeout=self.timeout
        )

        # 如果状态码是 4xx 或 5xx，将抛出 HTTPError 异常
        response.raise_for_status()

        return response.json()

    @log_decorator("utils.statistics.ElasticsearchSubmitter")
    def submit_bulk(self, document_obj_list: List[Union[SubmitterDataSwitchStatusHistory]]) -> Dict[str, Any]:
        """
        使用 _bulk API 批量提交多个文档。
        并且支持不同的文档类型 <- 因为他们具体取决于各自的对象类型

        HACK 本质上是多次调用 submit_single 方法
        """
        respond_dict = {}
        for i in document_obj_list:
            respond_dict[i.timestame] = self.submit_single(i)

        return respond_dict
