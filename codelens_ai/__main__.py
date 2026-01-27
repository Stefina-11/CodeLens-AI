import uvicorn
from codelens_ai.api.main import app
from loguru import logger

if __name__ == "__main__":
    logger.add("file__{time}.log", rotation="500 MB") # Log to file, rotate when file size exceeds 500 MB
    logger.info("Starting Uvicorn server...")
    uvicorn.run(app, host="0.0.0.0", port=8000)
