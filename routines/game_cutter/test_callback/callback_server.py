# callback_server.py
from fastapi import FastAPI, Request
# from lib.base_serv.log import LOG  # 假设你的log工具可以这样导入
import uvicorn

app = FastAPI(title="Callback Receiver")


@app.AtGameHelper.post("/test_callback")
async def handle_callback(request: Request):
    """
    接收并打印回调数据的端点
    """
    data = await request.json()
    print("=" * 50)
    print("🎉 成功接收到回调通知！ 🎉")
    print(f"回调数据: {data}")
    print("=" * 50)

    status = data.get("status")
    if status == "completed":
        print("\n测试结果：任务成功完成！\n")
    elif status == "failed":
        print(f"\n测试结果：任务失败，错误信息: {data.get('error')}\n")

    return {"status": "callback received"}

if __name__ == "__main__":
    # 监听在 9000 端口，避免和主应用冲突
    uvicorn.run(app, host="127.0.0.1", port=9000)
