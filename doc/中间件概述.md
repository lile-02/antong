
# fastapi 中间件

## 可能对你有帮助的QA（你打开这个文档想要找到的答案）

Q1: 层级/进出顺序是怎么样的？
A1: 外部请求->M0->M1->M2->...->Mn->Route->Services
A2: Services->Route->Mn->...->M2->M1->M0->外部响应

## 以下是AI生成
好的，我们来深入、详细地探讨一下 FastAPI 中的中间件 (Middleware)。

### 一、什么是中间件？(The "What")

想象一下一个工厂的流水线。一个产品（请求）从流水线的一端进入，经过多个工位（中间件）的加工，最终在流水线的另一端出来成为成品（响应）。

在 Web 框架中，**中间件 (Middleware)** 就是这样一个“工位”。它是一个函数或类，位于客户端请求和你的路由处理函数之间。每个请求在到达你的业务逻辑（例如 `@app.AtGameHelper.get("/")`）之前，都会先经过中间件；同样，你的业务逻辑生成的响应在发送给客户端之前，也会反向穿过这些中间件。

这个过程可以用一个经典的“洋葱模型”来比喻：

```
+-------------------------------------------------------------+
|                     Middleware 1 (Outer)                    |
|  +-------------------------------------------------------+  |
|  |                   Middleware 2 (Inner)                |  |
|  |  +-------------------------------------------------+  |  |
|  |  |                Your Application                 |  |  |
|  |  |  (e.g., @app.AtGameHelper.get("/") route handler)            |  |  |
|  |  +-------------------------------------------------+  |  |
|  +-------------------------------------------------------+  |
+-------------------------------------------------------------+

Request Flow:  ---> M1 ---> M2 ---> App
Response Flow: <--- M1 <--- M2 <--- App
```

*   **请求阶段**：请求从最外层的中间件（M1）流向最内层的中间件（M2），最后到达你的应用。在这一阶段，中间件可以读取、修改请求头，或者进行身份验证等操作。
*   **响应阶段**：你的应用生成响应后，这个响应会从内向外依次穿过中间件（从 App 到 M2 到 M1）。在这一阶段，中间件可以读取、修改响应体或响应头。**这正是你“劫持”和修改响应的地方**。

### 二、FastAPI 中间件的工作原理 (The "How")

FastAPI 是建立在 Starlette 工具包之上的，所以它的中间件机制也直接使用了 Starlette 的 `BaseHTTPMiddleware`。让我们来拆解我们之前用过的代码，理解每一部分的作用。

```python
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

class MyMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # --- 这是 "请求" 阶段 ---
        # 在这里，请求正流向你的应用
        # 你可以做一些事情，比如记录请求信息
        print(f"Request received for: {request.method} {request.url}")

        # 这个调用至关重要！
        # `await call_next(request)` 将请求传递给下一个处理单元
        # (可能是另一个中间件，也可能是你的路由函数)
        # 它会暂停在这里，直到你的路由函数执行完毕并返回一个响应
        response = await call_next(request)

        # --- 这是 "响应" 阶段 ---
        # 当代码执行到这里时，`response` 变量已经包含了
        # 你的路由函数生成的原始响应对象。
        # 这里就是你施展魔法，修改响应的地方！
        print(f"Response generated with status code: {response.status_code}")

        # ... 在这里添加修改响应的逻辑 ...

        return response
```

#### 关键组件解析：

1.  **`class MyMiddleware(BaseHTTPMiddleware)`**:
    *   我们通过继承 `BaseHTTPMiddleware` 来创建一个自定义中间件。这是一个 ASGI 规范的中间件接口。

2.  **`async def dispatch(self, request, call_next)`**:
    *   这是中间件的核心方法，每个请求都会调用它。
    *   `dispatch` 的意思是“分派”或“调度”，它负责调度请求的流转和响应的返回。

3.  **`request: Request`**:
    *   这是 Starlette 的 `Request` 对象，包含了所有关于传入请求的信息，例如：
        *   `request.method`: "GET", "POST", etc.
        *   `request.url`: 请求的 URL。
        *   `request.headers`: 请求头。
        *   `await request.json()`: 读取 JSON 请求体。
        *   `await request.body()`: 读取原始请求体（字节）。
    *   **注意**: 请求体只能被读取一次。如果你的中间件读取了它，你的路由函数就无法再次读取了。

4.  **`call_next: RequestResponseEndpoint`**:
    *   这是一个可调用的函数（`Callable`），你可以把它理解为“**调用下一个**”的指令。
    *   当你执行 `await call_next(request)` 时，你是在说：“好了，我的工作（请求阶段）做完了，把这个请求交给流水线上的下一个人吧。”
    *   这个调用的返回值 `response` 就是从“流水线后面”传回来的响应对象。

### 三、实现响应劫持和修改的详细步骤

现在，让我们把注意力集中在 `dispatch` 方法的**响应阶段**，也就是 `await call_next(request)` 之后的部分。

```python
# ... dispatch 方法内 ...
response = await call_next(request)

# 1. 【检查】是否需要修改
#    我们不希望修改所有类型的响应。比如文件下载、重定向、或者已经是错误格式的响应。
#    所以，先做个判断。
if not isinstance(response, (StreamingResponse, JSONResponse)) or not (200 <= response.status_code < 300):
    return response # 如果不符合条件，直接返回原始响应

# 2. 【读取】原始响应体
#    响应体是一个异步迭代器 (async iterator)，因为它可能是流式传输的（比如大文件）。
#    我们需要将这些数据块（chunks）拼接起来。
response_body = b""
async for chunk in response.body_iterator:
    response_body += chunk

# `response_body` 现在是 bytes 类型，例如: b'{"user_id":"fake_user_id","username":"John Doe"}'

# 3. 【解码和解析】
#    将字节流解码成字符串，再将 JSON 字符串解析成 Python 对象（字典或列表）。
try:
    original_data = json.loads(response_body.decode("utf-8"))
except (json.JSONDecodeError, UnicodeDecodeError):
    # 如果解码或解析失败（比如响应体不是有效的JSON），就放弃修改
    return response

# 4. 【修改】构建新的数据结构
#    这是你的核心业务需求。在这里，你可以随意添加、删除、修改字段。
unified_response_data = {
    "code": 0,
    "msg": "success",
    "data": original_data,
}

# 5. 【创建并返回新响应】
#    这是最关键的一步！你不能直接修改 `response.body`。
#    你必须创建一个全新的 `JSONResponse` 对象，把你的新数据放进去。
#    同时，别忘了把原始的状态码和头信息也一并传过去，以保持一致性。
return JSONResponse(
    content=unified_response_data,
    status_code=response.status_code,
    headers=dict(response.headers)
)
```

### 四、中间件的常见用例

除了统一响应格式，中间件还有许多强大的用途：

1.  **认证和授权**: 检查请求头中的 `Authorization` token，如果无效则直接返回 401 或 403 错误，根本不让请求进入业务逻辑。
2.  **日志记录**: 记录每个请求的详细信息（URL, method, IP 地址, 处理时间等）。
3.  **性能监控**: 在 `call_next` 前后记录时间，计算每个请求的处理耗时，并添加到响应头中（例如 `X-Process-Time`）。
4.  **CORS (跨域资源共享)**: FastAPI 内置的 `CORSMiddleware` 就是一个典型的例子，它为响应添加必要的 CORS 头。
5.  **全局异常处理**: 使用 `try...except` 包围 `await call_next(request)`，可以捕获应用中任何未被处理的异常，并返回一个标准格式的错误响应。

### 五、注意事项

*   **性能**: 中间件对**每一个**请求都会执行。因此，它的代码必须高效，避免进行耗时的同步操作。
*   **顺序**: 如果你添加了多个中间件，它们的执行顺序很重要。`app.AtGameHelper.add_middleware()` 的调用顺序决定了中间件的嵌套顺序。先添加的在最外层。
    ```python
    # LoggingMiddleware 会在 ProcessTimeMiddleware 的外层
    app.AtGameHelper.add_middleware(LoggingMiddleware)
    app.AtGameHelper.add_middleware(ProcessTimeMiddleware)
    ```
*   **状态**: 中间件实例在应用的生命周期内是共享的。尽量避免在 `self` 中存储特定于单个请求的状态。所有与请求相关的数据都应该从 `request` 对象中获取。

总而言之，中间件是 FastAPI (以及任何现代 Web 框架) 中一个极其强大和灵活的工具。对于实现横切关注点（cross-cutting concerns）——那些需要应用到很多甚至所有路由的功能——它是最理想、最优雅的解决方案。