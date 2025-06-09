from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter()


@router.get("/welcome", response_class=HTMLResponse)
async def welcome_page():
    return """
    <html>
        <head>
            <title>欢迎页</title>
        </head>
        <body>
            <h1>欢迎使用本系统</h1>
            <p>这是一个基础欢迎页面</p>
            <ul>
                <li><a href="/docs">API文档</a></li>
                <li><a href="/redoc">ReDoc文档</a></li>
            </ul>
        </body>
    </html>
    """

@router.get("/welcome/json")
async def welcome_json():
    return {
        "message": "欢迎使用本系统",
        "version": "1.0.0",
        "links": {
            "docs": "/docs",
            "redoc": "/redoc"
        }
    }
