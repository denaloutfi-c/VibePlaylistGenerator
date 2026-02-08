from pydantic import BaseModel, Field
from typing import List, Optional, Dict,Any

class SpotifyUser(BaseModel):
    id: str
    display_name: str
    images: List[Dict[str, Any]] = []

class SpotifyArtist(BaseModel):
    id: str
    name: str
    genres: List[str] = []
    popularity: int
    uri: str

class SpotifyTrack(BaseModel):
    id: str
    name: str
    artist_names: List[str]
    artist_ids: List[str]
    album_name: str
    genres: List[str] = []
    popularity: int
    uri: str
    preview_url: Optional[str] = None

class TasteProfile(BaseModel):
    user_id: str
    top_artists: List[SpotifyArtist]
    top_tracks: List[SpotifyTrack]
    genres_frequency: Dict[str, int]
    global_genres: List[str] = [] # Global vocabulary for vectorization
    avg_popularity: float
    timestamp: str = Field(default_factory=lambda: "2026-02-06T19:21:33+03:00")

class TasteZone(BaseModel):
    zone_id: int
    name: str
    centroid: List[float]
    top_genres: List[str]
    representative_artists: List[str]
    avg_popularity: float = 50.0

class AestheticDescription(BaseModel):
    keywords: List[str]
    temporal_anchor: str
    cultural_tags: List[str]
    year: Optional[str]
    color_palette: List[str]
    playlist_title: str

class VisionExtraction(BaseModel):
    search_query: str
    active_zone_ids: List[int]
    aesthetic: AestheticDescription

class ScoredTrack(BaseModel):
    id: str
    name: str
    artists: List[str]
    album: str
    preview_url: Optional[str] = None
    external_url: str
    popularity: int
    uri: str
    v_score: float = 0.0
    p_score: float = 0.0
    source_pool: str
