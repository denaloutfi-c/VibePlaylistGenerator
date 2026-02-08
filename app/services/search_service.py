import asyncio
import random
from typing import List, Dict, Any, Optional
from app.services.spotify_service import SpotifyService
from app.models.schemas import VisionExtraction, TasteZone, ScoredTrack
from app.core.logger import logger

class SpotifySearchService:
    def __init__(self, spotify_service: SpotifyService):
        self.sp_service = spotify_service
        self.sp = spotify_service.sp

    async def fan_out_search(self, vision: VisionExtraction, active_zones: List[TasteZone]) -> tuple:
        try:
            me = self.sp.me()
            user_country = me.get('country', 'US')
        except Exception:
            user_country = 'US'
        
        keyword_tasks = [
            self.search_spotify(vision.search_query, user_country, "keywords_query", extra_meta={"query": vision.search_query}),
            self.search_spotify(", ".join(vision.aesthetic.keywords), user_country, "keywords_list", extra_meta={"query": ", ".join(vision.aesthetic.keywords)})
        ]

        zone_tasks = []
        
        def format_genre_bracket(g_list):
            inner = ", ".join([f'"{g}"' for g in g_list])
            return f'genre:[{inner}]'

        for zone in active_zones:
            target_pop = zone.avg_popularity
            genres = zone.top_genres
            
            if not genres:
                continue

            num_samples = 3 if len(genres) >= 3 else len(genres)
            
            for _ in range(3):
                sample = random.sample(genres, k=num_samples)
                q = format_genre_bracket(sample)
                zone_tasks.append(self.search_spotify(q, user_country, f"zone_{zone.zone_id}", extra_meta={"target_popularity": target_pop, "query": q}))

        user_tasks = []
        for zone in active_zones:
            if zone.representative_artists:
                artist_query = f"artist:{zone.representative_artists[0]}"
                user_tasks.append(self.search_spotify(artist_query, user_country, f"user_artist_{zone.zone_id}", limit=5, extra_meta={"query": artist_query}))

        all_tasks = keyword_tasks + zone_tasks + user_tasks
        results = await asyncio.gather(*all_tasks)

        pools = {"keywords": [], "zones": [], "user": []}
        raw_debug = []

        for res, pool_type, extra_meta in results:
            raw_debug.append({
                "pool_tag": pool_type,
                "query": extra_meta.get("query", "N/A"),
                "results_count": len(res),
                "raw_tracks": [{"id": t['id'], "name": t['name'], "artists": [a['name'] for a in t['artists']], "popularity": t['popularity']} for t in res]
            })

            if "keywords" in pool_type:
                pools["keywords"].extend(res)
            elif "zone" in pool_type:
                target_pop = extra_meta.get("target_popularity", 50)
                pools["zones"].extend([{"track": t, "target_popularity": target_pop} for t in res])
            elif "user" in pool_type:
                pools["user"].extend(res)

        return pools, raw_debug

    async def search_spotify(self, query: str, market: str, pool_tag: str, limit: int = 10, extra_meta: Dict = None) -> tuple:
        try:
            logger.debug(f"Searching Spotify: {query} [Pool: {pool_tag}]")
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, lambda: self.sp.search(
                q=query,
                type="track",
                market=market,
                limit=limit
            ))
            tracks = result.get('tracks', {}).get('items', [])
            playable_tracks = [t for t in tracks if t.get('is_playable', True)]
            return playable_tracks, pool_tag, extra_meta or {}
        except Exception as e:
            logger.error(f"Spotify search failed for query '{query}': {str(e)}")
            return [], pool_tag, extra_meta or {}
