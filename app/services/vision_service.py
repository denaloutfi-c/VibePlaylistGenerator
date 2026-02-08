import google.genai as genai
from app.core.config import settings
from app.core.logger import logger
from app.models.schemas import VisionExtraction, TasteZone
from typing import List
from PIL import Image
import json
import time

class VisionService:
    def __init__(self):
        self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
        logger.info("VisionService initialized with Gemini 2.5 Flash ")

    async def analyze_vibe(self, image: Image.Image, zones: List[TasteZone]) -> VisionExtraction:
      
        zone_context = "\n".join([f"- Zone ID {z.zone_id}: {z.name} (Major genres: {', '.join(z.top_genres)})" for z in zones])


        prompt = f"""
        Music VLM Analyzer (Semantic Bridge):
        Analyze this image and map it to the user's specific "Musical Taste Zones".
        
        Available User Taste Zones:
        {zone_context}
        
        Task:
        1. Select the 1-2 most relevant Zone IDs from the list above.
        2. Generate a 5-word Spotify search query.
        3. Extract aesthetic metadata.
        
        Output Strictly as JSON with this structure:
        {{
            "search_query": "5-word query string",
            "active_zone_ids": [integer_id],
            "aesthetic": {{
                "keywords": ["keyword1", "keyword2"],
                "temporal_anchor": "era e.g. 1970s",
                "cultural_tags": ["tag1", "tag2"],
                "year": "1800-1900",
                "color_palette": ["color1", "color2"],
                "playlist_title": "string title"
            }}
        }}
        
        Constraints:

        - Respond ONLY with the JSON object.
        """

        for attempt in range(3):
            try:

                response = self.client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=[prompt, image],
                    config={
                        "response_mime_type": "application/json",
                        "temperature": 0.4
                    }
                )
                
                logger.debug(f"Raw VLM Response: {response.text}")
                res_data = json.loads(response.text)
                

                return VisionExtraction(**res_data)
                
            except Exception as e:
                #  429combining  new general error handling
                if "429" in str(e) and attempt < 2:
                    wait_time = (attempt + 1) * 10
                    logger.warning(f"Rate limited (429). Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Vision analysis failed on attempt {attempt+1}: {str(e)}")
                    if attempt == 2: break

 
        raise Exception("Vision analysis failed after multiple attempts.")
