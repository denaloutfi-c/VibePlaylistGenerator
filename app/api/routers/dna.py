from fastapi import APIRouter, HTTPException
from app.services.spotify_service import SpotifyService
from app.services.clustering_service import ClusteringService
from app.services.vector_store_service import VectorStoreService
from app.core.logger import logger
from pydantic import BaseModel

router = APIRouter()

class IngestResponse(BaseModel):
    user_id: str
    zones_count: int
    message: str

@router.get("/me")
async def get_me():

    try:
        sp_service = SpotifyService()
        user_info = await sp_service.get_current_user_profile()
        if not user_info:
            raise HTTPException(status_code=401, detail="Not authenticated with Spotify")
        return user_info
    except Exception as e:
        logger.error(f"API: Failed to fetch user profile: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/ingest", response_model=IngestResponse)
async def ingest_dna():
    """
    Triggers the full DNA Ingestion pipeline:
    1. Spotify Extraction
    2. K-Means Clustering
    3. LLM Zone Labeling
    4. Pinecone Persistence
    """
    try:
        sp_service = SpotifyService()
        profile = await sp_service.get_user_dna()
        
        cluster_service = ClusteringService()
        vectors = cluster_service.vectorize_tracks(profile)
        clustering_res = cluster_service.run_kmeans(vectors)
        zones = await cluster_service.label_zones(profile, clustering_res)
        
        db_service = VectorStoreService()
        db_service.upsert_zones(profile.user_id, zones)
        
        logger.info(f"API: DNA Ingestion complete for user {profile.user_id}")
        
        return IngestResponse(
            user_id=profile.user_id,
            zones_count=len(zones),
            message="Successfully ingested DNA and updated Taste Zones"
        )
    except Exception as e:
        logger.error(f"API: DNA Ingestion failed: {str(e)}")
from typing import List, Dict, Any
from app.models.schemas import TasteZone

@router.get("/zones/{user_id}", response_model=List[TasteZone])
async def get_zones(user_id: str):
    """
    Fetches the Taste Zones for a specific user from Pinecone.
    """
    try:
        db_service = VectorStoreService()
        matches = db_service.get_user_zones(user_id)
        
        zones = []
        for m in matches:
            meta = m['metadata']
            zones.append(TasteZone(
                zone_id=int(m['id'].split('#')[-1]),
                name=meta['zone_name'],
                centroid=[], # not needed here
                top_genres=meta['top_genres'],
                representative_artists=meta['artists'],
                avg_popularity=meta.get('avg_popularity', 50.0)
            ))
        return zones
    except Exception as e:
        logger.error(f"API: Failed to fetch zones: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
