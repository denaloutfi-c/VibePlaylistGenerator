from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routers import dna, engine, playlist, auth
from app.core.config import settings
from app.core.logger import logger

app = FastAPI(
    title=settings.APP_NAME,
    description="Dina Vibe Engine API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

#  Routers
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(dna.router, prefix="/api/dna", tags=["DNA"])
app.include_router(engine.router, prefix="/api/engine", tags=["Engine"])
app.include_router(playlist.router, prefix="/api/playlist", tags=["Playlist"])

@app.get("/")
async def root():
    return {"status": "healthy", "message": "Dina Vibe Engine API is live"}

@app.on_event("startup")
async def startup_event():
    logger.info(f"{settings.APP_NAME} API started successfully")
