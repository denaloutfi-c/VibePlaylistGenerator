from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from app.services.vision_service import VisionService
from app.services.spotify_service import SpotifyService
from app.services.search_service import SpotifySearchService
from app.services.reranker_service import ReRankerService
from app.models.schemas import VisionExtraction, TasteZone, ScoredTrack
from app.core.logger import logger
from app.core.debug_logger import save_debug_log
from PIL import Image
import io
import json
from pydantic import BaseModel
from typing import List, Dict, Any

router = APIRouter()

@router.post("/analyze", response_model=VisionExtraction)
async def analyze_image(
    file: UploadFile = File(...),
    zones_json: str = Form(...) 
):
    """
    Analyzes an image and extracts the aesthetic vibe.
    """
    try:

        img_bytes = await file.read()
        image = Image.open(io.BytesIO(img_bytes))
        
        zones_data = json.loads(zones_json)
        zones = [TasteZone(**z) for z in zones_data]
        
        vision_service = VisionService()
        extraction = await vision_service.analyze_vibe(image, zones)
        
        return extraction
    except Exception as e:
        logger.error(f"API: Vision analysis failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

class SearchRankRequest(BaseModel):
    extraction: VisionExtraction
    user_zones: List[TasteZone]

@router.post("/search-and-rank", response_model=List[ScoredTrack])
async def search_and_rank(request: SearchRankRequest):
    """
    The search matrix and the re-ranker.
    """
    try:
        sp_service = SpotifyService()
        search_service = SpotifySearchService(sp_service)
        reranker = ReRankerService()
        
        active_zones = [z for z in request.user_zones if z.zone_id in request.extraction.active_zone_ids]
        
        pools, raw_debug = await search_service.fan_out_search(request.extraction, active_zones)
        
        final_tracks = await reranker.orchestrate(
            pools, 
            request.extraction, 
            request.user_zones, 
            sp_service.sp
        )

        debug_payload = {
            "extraction": request.extraction.dict(),
            "active_zones": [z.dict() for z in active_zones],
            "raw_spotify_results": raw_debug,
            "final_ranked_results": [t.dict() for t in final_tracks]
        }
        save_debug_log("search_flow", debug_payload)
        
        return final_tracks
    except Exception as e:
        logger.error(f"API: Search and Rank failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
