import numpy as np
import json
from typing import List, Dict, Any
from app.models.schemas import VisionExtraction, TasteZone, ScoredTrack
from app.core.logger import logger
from app.core.config import settings
import google.genai as genai

class ReRankerService:
    def __init__(self):
        try:
            
            self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
            logger.info("ReRankerService: Gemini Client initialized for Cloud Ranking")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini for ranking: {str(e)}")
            self.client = None

    async def rank_pool_1(self, tracks: List[Dict], aesthetic_desc: str, sp: Any) -> List[ScoredTrack]:
        """
        Keywords. rank by "LLM" but i will convert it to a semantic matching score
        """
        if not self.client or not tracks:
            return [self._map_to_scored(t, "keywords") for t in tracks[:5]]


        artist_ids = list(set([a['id'] for t in tracks for a in t['artists']]))
        artist_genres = {}
        try:
            for i in range(0, len(artist_ids), 50):
                batch = artist_ids[i:i+50]
                res = sp.artists(batch)
                for a in res['artists']:
                    artist_genres[a['id']] = a.get('genres', [])
        except Exception as e:
            logger.warning(f"Failed to fetch artist genres: {str(e)}")

        candidates = []
        for track in tracks[:20]:
            genres = []
            for a in track['artists']:
                genres.extend(artist_genres.get(a['id'], []))
            
            candidates.append({
                "id": track['id'],
                "name": track['name'],
                "artist": ", ".join([a['name'] for a in track['artists']]),
                "album": track['album']['name'],
                "genres": list(set(genres))
            })


        prompt = f"""
        Role: Senior Music Suggestion Engine
        Task: Rank the following songs based on their "vibe match" to the provided aesthetic.

        Aesthetic Description: "{aesthetic_desc}"

        Candidate Songs:
        {json.dumps(candidates, indent=2)}

        Instructions:
        1. Analyze the song titles, artists, and genres against the aesthetic.
        2. Assign a score between 0.0 and 1.0 (v_score) to each song based on semantic and atmospheric fit.
        3. Return only the top 5 songs.

        Output Format:
        Return a JSON object with a "ranked_ids" key containing a list of objects:
        {{ "ranked_ids": [ {{"id": "song_id_1", "v_score": 0.95}}, ... ] }}
        """

        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-flash-lite",
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "temperature": 0.2 
                }
            )
            
            res_json = json.loads(response.text)
            rankings = {item['id']: item['v_score'] for item in res_json.get("ranked_ids", [])}
            

            scored_tracks = []
            for track in tracks:
                if track['id'] in rankings:
                    scored = self._map_to_scored(track, "keywords")
                    scored.v_score = float(rankings[track['id']])
                    scored_tracks.append(scored)

       
            scored_tracks.sort(key=lambda x: x.v_score, reverse=True)
            return scored_tracks[:5]

        except Exception as e:
            logger.error(f"Gemini LLM ranking failed: {str(e)}")
            return [self._map_to_scored(t, "keywords") for t in tracks[:5]]

    def rank_pool_2(self, tracks_with_zones: List[Dict[str, Any]], zones: List[TasteZone]) -> List[ScoredTrack]:
        """
        Taste Zones. Rank by popularity proximity to the cluster's average popularity
        """
        
        scored_tracks = []
        for item in tracks_with_zones:
            track = item['track']
            target_pop = item.get('target_popularity', 50)
            
            pop = track.get('popularity', 50)
            p_score = 1.0 - (abs(pop - target_pop) / 100.0)
            
            scored = self._map_to_scored(track, "zones")
            scored.p_score = p_score
            scored_tracks.append(scored)


        scored_tracks.sort(key=lambda x: x.p_score, reverse=True)
        return scored_tracks[:5]

    def rank_pool_3(self, tracks: List[Dict]) -> List[ScoredTrack]:
        """
        From User. Simple selection.
        """
        return [self._map_to_scored(t, "user") for t in tracks[:2]]

    def _map_to_scored(self, track: Dict, pool: str) -> ScoredTrack:
        return ScoredTrack(
            id=track['id'],
            name=track['name'],
            artists=[a['name'] for a in track['artists']],
            album=track['album']['name'],
            preview_url=track.get('preview_url'),
            external_url=track['external_urls']['spotify'],
            popularity=track.get('popularity', 0),
            uri=track['uri'],
            source_pool=pool
        )

    async def orchestrate(self, pools: Dict[str, List[Any]], vision: VisionExtraction, zones: List[TasteZone], sp: Any) -> List[ScoredTrack]:
        """
         5 from P1, 5 from P2, 2 from P3.
        """

        aesthetic_desc = f"{vision.aesthetic.playlist_title} {', '.join(vision.aesthetic.keywords)} {vision.aesthetic.temporal_anchor}"
        

        p1 = await self.rank_pool_1(pools['keywords'], aesthetic_desc, sp)
        

        p2 = self.rank_pool_2(pools['zones'], zones)
        

        p3 = self.rank_pool_3(pools['user'])

        final_list = p1 + p2 + p3
        
        final_list = p1 + p2 + p3
        

        unique_tracks = []
        seen_ids = set()
        for t in final_list:
            if t.id not in seen_ids:
                unique_tracks.append(t)
                seen_ids.add(t.id)

        return unique_tracks
