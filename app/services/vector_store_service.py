from pinecone import Pinecone, ServerlessSpec
from app.core.config import settings
from app.core.logger import logger
from app.models.schemas import TasteZone
from typing import List, Dict
import time

class VectorStoreService:
    def __init__(self):
        if not settings.PINECONE_API_KEY:
            logger.warning("PINECONE_API_KEY not found. Vector store operations will be skipped.")
            self.pc = None
            return

        self.pc = Pinecone(api_key=settings.PINECONE_API_KEY)
        self.index_name = settings.PINECONE_INDEX_NAME
        self._ensure_index()
        self.index = self.pc.Index(self.index_name)
        logger.info(f"VectorStoreService initialized for index: {self.index_name}")

    def _ensure_index(self):
        if self.index_name not in self.pc.list_indexes().names():
            logger.info(f"Creating Pinecone index: {self.index_name}")
            self.pc.create_index(
                name=self.index_name,
                dimension=75, # Max 
                metric='cosine',
                spec=ServerlessSpec(cloud='aws', region='us-east-1')
            )
            while not self.pc.describe_index(self.index_name).status['ready']:
                time.sleep(1)

    def upsert_zones(self, user_id: str, zones: List[TasteZone]):
        if not self.pc: return

        vectors = []
        for zone in zones:
            # 1. Pad centroid to exactly 75 dimensions
            raw_centroid = zone.centroid
            dim_size = len(raw_centroid)
            padded_centroid = raw_centroid + [0.0] * (75 - dim_size)
            
            # 2. Prepare metadata
            vectors.append({
                "id": f"{user_id}#zone#{zone.zone_id}",
                "values": padded_centroid,
                "metadata": {
                    "user_id": user_id,
                    "zone_name": zone.name,
                    "dimension_size": dim_size,
                    "top_genres": zone.top_genres,
                    "artists": zone.representative_artists,
                    "avg_popularity": zone.avg_popularity
                }
            })

        try:
            self.index.upsert(vectors=vectors, namespace="taste_zones")
            logger.info(f"Successfully upserted {len(vectors)} zones for user: {user_id} (Padded to 75d)")
        except Exception as e:
            logger.error(f"Pinecone upsert failed: {str(e)}")

    def get_user_zones(self, user_id: str) -> List[Dict]:
        if not self.pc: return []
        
        try:
            results = self.index.query(
                vector=[0.0] * 75, 
                filter={"user_id": user_id},
                top_k=20,
                include_metadata=True,
                namespace="taste_zones"
            )
            return results.get('matches', [])
        except Exception as e:
            logger.error(f"Pinecone query failed: {str(e)}")
            return []
