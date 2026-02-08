import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from app.models.schemas import TasteProfile, SpotifyTrack, TasteZone
from app.core.logger import logger
from app.core.config import settings
from typing import List, Dict, Any
import google.genai as genai
import json


class ClusteringService:
    def __init__(self):
        self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
        logger.info("clusteringService initialized with Gemini integration")

    def vectorize_tracks(self, profile: TasteProfile) -> np.ndarray:

        vocab = profile.global_genres
        vocab_map = {genre: i for i, genre in enumerate(vocab)}
        
        vectors = []
        for track in profile.top_tracks:
            v = np.zeros(len(vocab))
            for g in track.genres:
                if g in vocab_map:
                    v[vocab_map[g]] = 1
            vectors.append(v)
            
        return np.array(vectors)

    def run_kmeans(self, vectors: np.ndarray, max_k: int = 8) -> Dict[str, Any]:
        """
         best k using Silhouette Score (max 8).
        """
        num_samples = len(vectors)
        if num_samples < 2:
            return {"labels": np.zeros(num_samples, dtype=int), "centroids": vectors, "k": 1}

        best_k = 2
        best_score = -1
        best_kmeans = None
        
        # Limit k by sample size
        actual_max_k = min(max_k, num_samples - 1)
        
        if actual_max_k < 2:
             kmeans = KMeans(n_clusters=1, random_state=42, n_init=10).fit(vectors)
             return {"labels": kmeans.labels_, "centroids": kmeans.cluster_centers_, "k": 1}

        for k in range(2, actual_max_k + 1):
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            labels = kmeans.fit_predict(vectors)
            score = silhouette_score(vectors, labels)
            
            if score > best_score:
                best_score = score
                best_k = k
                best_kmeans = kmeans
        
        logger.info(f"Optimal k found: {best_k} (Silhouette Score: {best_score:.4f})")
        return {
            "labels": best_kmeans.labels_,
            "centroids": best_kmeans.cluster_centers_,
            "k": best_k
        }

    async def label_zones(self, profile: TasteProfile, clustering_res: Dict) -> List[TasteZone]:
        """
        llm labels zones
        """
        vocab = profile.global_genres
        centroids = clustering_res["centroids"]
        labels = clustering_res["labels"]
        k = clustering_res["k"]
        

        zones_data = []
        for i in range(k):
            centroid = centroids[i]
            top_genre_indices = np.argsort(centroid)[-5:][::-1]
            top_genres = [vocab[idx] for idx in top_genre_indices if centroid[idx] > 0]
            cluster_tracks = [profile.top_tracks[j] for j, label in enumerate(labels) if label == i]
            rep_artists = list(set([artist for track in cluster_tracks for artist in track.artist_names]))[:3]
            zones_data.append({
                "id": i,
                "genres": top_genres,
                "artists": rep_artists
            })


        prompt = f"""
        Music Taste Profile Analysis:
        I have clustered a user's music library into {k} distinct "Taste Zones".
        For each zone, I will provide the top genres and representative artists.
        
        Task: 
        Generate a creative, evocative, and unique name for EACH zone. 
        Names should be concise (1-4 words) and capture the atmospheric "vibe".
        Avoid generic names like "Zone 1" or "Indie Mix".
        
        Zones to name:
        {json.dumps(zones_data, indent=2)}
        
        Output format:
        Return a JSON object with a "names" key containing a list of strings in the exact same order as the input zones.
        Example: {{"names": ["Velvet Midnight", "Dune Synth", ...]}}
        """

        try:

            response = self.client.models.generate_content(
                model="gemini-2.5-flash-lite",
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "temperature": 0.8
                }
            )
            res_names = json.loads(response.text).get("names", [])
        except Exception as e:
            logger.error(f"Batched LLM labeling failed: {str(e)}")

            res_names = []
            for zd in zones_data:
                g = zd["genres"]
                name = f"{g[0].title()} & {g[1].title()}" if len(g) >= 2 else (g[0].title() if g else "Pure Vibe")
                res_names.append(name)

        #  TasteZone object
        zones = []
        for i in range(k):
            name = res_names[i] if i < len(res_names) else f"Taste Hub {i+1}"
            centroid = centroids[i]
            top_genre_indices = np.argsort(centroid)[-5:][::-1]
            top_genres = [vocab[idx] for idx in top_genre_indices if centroid[idx] > 0]
            cluster_tracks = [profile.top_tracks[j] for j, label in enumerate(labels) if label == i]
            rep_artists = list(set([artist for track in cluster_tracks for artist in track.artist_names]))[:3]
            
            #  dynamic popularity for the zone
            avg_pop = float(np.mean([t.popularity for t in cluster_tracks])) if cluster_tracks else 50.0

            zones.append(TasteZone(
                zone_id=i,
                name=name,
                centroid=np.round(centroid, 4).tolist(),
                top_genres=top_genres,
                representative_artists=rep_artists,
                avg_popularity=avg_pop
            ))

        logger.info(f"Successfully labeled {len(zones)} taste zones using a single profile pass.")
        return zones
