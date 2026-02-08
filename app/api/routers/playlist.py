from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from app.services.spotify_service import SpotifyService
from app.core.logger import logger
import json
from typing import List, Dict, Any

router = APIRouter()

@router.post("/create")
async def create_playlist(
    name: str = Form(...),
    description: str = Form(...),
    track_uris_json: str = Form(...),
    cover_image: UploadFile = File(None)
):
    """
    Creates a private Spotify playlist, adds tracks, and  uploads a cover image.
    """
    try:

        track_uris = json.loads(track_uris_json)
        
        sp_service = SpotifyService()
        

        playlist = await sp_service.create_vibe_playlist(
            name=name,
            description=description,
            track_uris=track_uris
        )
        
        if not playlist:
            raise HTTPException(status_code=500, detail="Failed to create playlist on Spotify")


        if cover_image:
            img_bytes = await cover_image.read()
            success = await sp_service.upload_playlist_cover(
                playlist_id=playlist['id'],
                image_bytes=img_bytes
            )
            if not success:
                logger.warning(f"Playlist {playlist['id']} created, but cover upload failed.")

        return {
            "status": "success",
            "playlist_id": playlist['id'],
            "playlist_url": playlist['external_urls']['spotify'],
            "message": "Playlist created successfully"
        }
    except Exception as e:
        logger.error(f"API: Playlist creation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
