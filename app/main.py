from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from .api import router
from loguru import logger

app = FastAPI(title="CodeLens-AI", version="0.1.0", description="Local AI-powered code reviewer")

app.include_router(router, prefix="")

# serve UI
app.mount("/ui", StaticFiles(directory="app/ui"), name="ui")

@app.on_event("startup")
async def startup():
    logger.info("CodeLens-AI starting up")

@app.get("/", include_in_schema=False)
async def root():
    """Redirect root to the UI index page."""
    return RedirectResponse(url="/ui/index.html")
