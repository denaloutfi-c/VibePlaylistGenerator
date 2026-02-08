from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from app.services.spotify_service import SpotifyService
from spotipy.oauth2 import SpotifyOAuth
from app.core.config import settings
from app.core.logger import logger

router = APIRouter()

def get_auth_manager():
    return SpotifyOAuth(
        client_id=settings.CLIENT_ID,
        client_secret=settings.CLIENT_SECRET,
        redirect_uri=settings.REDIRECT_URL,
        scope=settings.SCOPE,
        open_browser=False
    )

@router.get("/url")
async def get_auth_url():
    try:
        auth_manager = get_auth_manager()
        return {"url": auth_manager.get_authorize_url()}
    except Exception as e:
        logger.error(f"Failed to generate auth URL: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/callback")
async def callback(code: str):
    try:
        auth_manager = get_auth_manager()
        token_info = auth_manager.get_access_token(code)

        logger.info("Successfully swapped code for token and saved to cache")

        return RedirectResponse(url="http://localhost:8501")
    except Exception as e:
        logger.error(f"Auth callback failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
