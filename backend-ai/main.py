from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI

from app.api.asr import router as asr_router
from app.api.knowledge import router as knowledge_router
from app.api.scenic_spots import router as scenic_spots_router
from app.api.tts import router as tts_router

PROJECT_ROOT = Path(__file__).resolve().parent

load_dotenv(PROJECT_ROOT / ".env", override=True)
load_dotenv(PROJECT_ROOT / ".env.example", override=False)

app = FastAPI(
    title="Scenic Digital Human Backend",
    version="0.1.0",
    description="AI backend for scenic digital human guide system",
)

app.include_router(knowledge_router)
app.include_router(scenic_spots_router)
app.include_router(asr_router)
app.include_router(tts_router)


@app.get("/")
async def root():
    return {
        "name": "scenic-digital-human-backend",
        "status": "ready",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
