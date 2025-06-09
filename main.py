
from fastapi import FastAPI

import fastapi_cdn_host

from app.hello import router as hello_router
import app.routes as routes

app = FastAPI()
fastapi_cdn_host.patch_docs(app)

app.include_router(hello_router, tags=["welcome"])
app.include_router(routes.game_helper_router)

@app.get("/")
async def root():
    return {"message": "Hello World"}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8906, reload=True)