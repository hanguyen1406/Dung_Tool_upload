import uvicorn
from fastapi import FastAPI
from contextlib import asynccontextmanager
from api.routes import scheduler_router, settings_router, devices_router, accounts_router
from api.dependencies import init_scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_scheduler()   # Auto-start nếu config có sheet_url
    yield

app = FastAPI(title="TikTok Farm API", lifespan=lifespan)
app.include_router(settings_router.router,   prefix="/settings")
app.include_router(scheduler_router.router,  prefix="/scheduler")
app.include_router(devices_router.router,    prefix="/devices")
app.include_router(accounts_router.router, prefix="/accounts")
# app.include_router(cleaner.router,    prefix="/cleaner")

if __name__ == "__main__":
    uvicorn.run("main:app", host="localhost", port=8000, reload=True)