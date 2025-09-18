# test_client.py
import httpx
import asyncio

# --- 配置 ---
BASE_URL = "http://127.0.0.1:8906"  # 你的主应用地址
CALLBACK_URL = "http://127.0.0.1:9000/test_callback"  # 你的回调服务器地址
TEST_TOKEN = "my-secret-test-token"  # 和 main_for_testing.py 中设置的一致


async def test_begin_cut():
    """测试开始游戏切片接口"""
    print("\n--- 1. 测试 /begin_game_cut 接口 ---")

    # 构造请求体
    payload = {
        "token": TEST_TOKEN,
        "id": "sample",  # 这个 id 必须在 main_for_testing.py 的配置中存在
        "callback_url": CALLBACK_URL
    }

    print(f"发送请求到: {BASE_URL}/game_cutter/begin_game_cut")
    print(f"请求体: {payload}")

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(f"{BASE_URL}/game_cutter/begin_game_cut", json=payload, timeout=10)

            print(f"立即收到响应 - 状态码: {response.status_code}")
            print(f"立即收到响应 - 内容: {response.json()}")

            if response.status_code == 200:
                print("\n✅ 接口立即返回成功 (202 Accepted)。现在请等待后台任务完成并检查回调服务器的输出...")
            else:
                print("\n❌ 测试失败：接口未能正确启动任务。")

        except httpx.ConnectError:
            print("\n❌ 连接错误：请确保你的 FastAPI 主应用正在运行在 8000 端口。")


async def test_interrupt():
    """测试中断接口"""
    print("\n--- 2. 测试 /game_cutter_interupt 接口 ---")
    print(f"发送请求到: {BASE_URL}/game_cutter/game_cutter_interupt")

    async with httpx.AsyncClient() as client:
        try:
            # 正常情况下，需要先设置 config.GAME_CUTTER_RUNNING = True
            # 但我们这里只是测试路由是否能被调用
            response = await client.post(f"{BASE_URL}/game_cutter/game_cutter_interupt")

            print(f"收到响应 - 状态码: {response.status_code}")
            print(f"收到响应 - 内容: {response.json()}")

            # 因为我们没有启动任务，所以期望收到 "游戏切片未开始"
            if response.status_code == 200 and response.json().get("code") == 400:
                print("\n✅ 中断接口测试成功（按预期返回'未开始'）。")
            else:
                print("\n❌ 中断接口测试失败。")

        except httpx.ConnectError:
            print("\n❌ 连接错误：请确保你的 FastAPI 主应用正在运行在 8000 端口。")


async def test_trans():
    '''测试透传参数接口'''
    payload = {
        "data": {
            "token": TEST_TOKEN,
            "gamecutter_config": {
                "process_name": "PlantsVsZombiesRH.exe",
                "cutter_segment": {
                    "sample": {
                        "agent_save_slot": {
                            "M:\\M\\MP0000\\PlantsVsZombiesRH\\AtConfig\\save_slot\\sample": "C:\\Users\\Administrator\\AppData\\LocalLow\\LanPiaoPiao\\PlantsVsZombiesRH"
                        },
                        "recognition_model": "pvz_rh_sample.pt",
                        "action_queues": {
                            "stage_1": [
                                {
                                    "action_type": "mouse",
                                    "action_name": "left_click",
                                    "action_coordinate": [
                                        921,
                                        736
                                    ],
                                    "delay": 0.5
                                },
                                {
                                    "action_type": "mouse",
                                    "action_name": "left_click",
                                    "action_coordinate": [
                                        1197,
                                        386
                                    ],
                                    "delay": 0.5
                                }
                            ],
                            "stage_2": [
                                {
                                    "action_type": "mouse",
                                    "action_name": "left_click",
                                    "action_coordinate": [
                                        200,
                                        290
                                    ],
                                    "delay": 0.5
                                }
                            ],
                            "stage_3": [
                                {
                                    "action_type": "mouse",
                                    "action_name": "left_click",
                                    "action_coordinate": [
                                        1100,
                                        520
                                    ],
                                    "delay": 0.5
                                }
                            ],
                            "unknown_common": [],
                            "unknown_game": []
                        },
                        "finish_tag": "start",
                        "finish_action": [
                            {
                                "action_type": "mouse",
                                "action_name": "left_click",
                                "action_coordinate": [
                                    320,
                                    400
                                ],
                                "delay": 0.5
                            },
                            {
                                "action_type": "mouse",
                                "action_name": "left_click",
                                "action_coordinate": [
                                    320,
                                    400
                                ],
                                "delay": 0.5
                            },
                            {
                                "action_type": "mouse",
                                "action_name": "left_click",
                                "action_coordinate": [
                                    320,
                                    260
                                ],
                                "delay": 0.5
                            },
                            {
                                "action_type": "mouse",
                                "action_name": "left_click",
                                "action_coordinate": [
                                    400,
                                    280
                                ],
                                "delay": 0.5
                            }
                        ],
                        "alert_tag": "unknown_game",
                        "alert_msg": "unknown picture"
                    }
                }
            }
        }
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(f"{BASE_URL}/trans_param/transmission_parameters", json=payload)

            print(f"收到响应 - 状态码: {response.status_code}")
            print(f"收到响应 - 内容: {response.json()}")

            if response.status_code == 200:
                print("\n✅ 透传参数接口测试成功。")
            else:
                print("\n❌ 透传参数接口测试失败。")

        except httpx.ConnectError:
            print("\n❌ 连接错误：请确保你的 FastAPI 主应用正在运行在 8906 端口。")


async def main():
    await test_trans()
    await test_begin_cut()
    # 等待一下，让回调有机会完成，虽然这不是必须的
    await asyncio.sleep(8)
    await test_interrupt()


if __name__ == "__main__":
    asyncio.run(main())
