import requests
import io
import json
from PIL import Image
from typing import List, Dict, Any
from app.models.schemas import VisionExtraction, TasteZone, ScoredTrack

import os

BASE_URL = os.getenv("API_URL", "http://localhost:8000/api")

class VibeAPIClient:
    @staticmethod
    def get_auth_url() -> str:
        response = requests.get(f"{BASE_URL}/auth/url")
        response.raise_for_status()
        return response.json()["url"]

    @staticmethod
    def _convert_to_bytes(image: Image.Image, format: str = "PNG") -> bytes:
        img_byte_arr = io.BytesIO()
        if format.upper() == "JPEG" and image.mode != "RGB":
            image = image.convert("RGB")
        
        image.save(img_byte_arr, format=format)
        return img_byte_arr.getvalue()

    @staticmethod
    def get_me() -> Dict[str, Any]:
        response = requests.get(f"{BASE_URL}/dna/me")
        response.raise_for_status()
        return response.json()

    @staticmethod
    def ingest_dna() -> Dict[str, Any]:
        response = requests.post(f"{BASE_URL}/dna/ingest")
        response.raise_for_status()
        return response.json()

    @staticmethod
    def get_zones(user_id: str) -> List[TasteZone]:
        response = requests.get(f"{BASE_URL}/dna/zones/{user_id}")
        response.raise_for_status()
        return [TasteZone(**z) for z in response.json()]

    @staticmethod
    def analyze_image(image: Image.Image, zones: List[TasteZone]) -> VisionExtraction:
        img_bytes = VibeAPIClient._convert_to_bytes(image, format="PNG")
        
        files = {"file": ("image.png", img_bytes, "image/png")}
        data = {"zones_json": json.dumps([z.dict() for z in zones])}
        
        response = requests.post(f"{BASE_URL}/engine/analyze", files=files, data=data)
        response.raise_for_status()
        return VisionExtraction(**response.json())

    @staticmethod
    def search_and_rank(extraction: VisionExtraction, zones: List[TasteZone]) -> List[ScoredTrack]:
        payload = {
            "extraction": extraction.dict(),
            "user_zones": [z.dict() for z in zones]
        }
        response = requests.post(f"{BASE_URL}/engine/search-and-rank", json=payload)
        response.raise_for_status()
        return [ScoredTrack(**t) for t in response.json()]

    @staticmethod
    def create_playlist(name: str, description: str, track_uris: List[str], image: Image.Image = None) -> Dict[str, Any]:
        data = {
            "name": name,
            "description": description,
            "track_uris_json": json.dumps(track_uris)
        }
        files = None
        if image:

            img_bytes = VibeAPIClient._convert_to_bytes(image, format="JPEG")
            files = {"cover_image": ("cover.jpg", img_bytes, "image/jpeg")}
            
        response = requests.post(f"{BASE_URL}/playlist/create", data=data, files=files)
        response.raise_for_status()
        return response.json()
