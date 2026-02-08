import asyncio
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from app.core.config import settings
from app.core.logger import logger
from app.models.schemas import SpotifyArtist, SpotifyTrack, TasteProfile
from typing import List, Dict, Any, Optional, Set, Union
from collections import Counter
import base64
import io
from PIL import Image

class SpotifyService:
    def __init__(self, auth_manager: Optional[SpotifyOAuth] = None):
        try:
            self.sp = spotipy.Spotify(auth_manager=auth_manager or SpotifyOAuth(
                client_id=settings.CLIENT_ID,
                client_secret=settings.CLIENT_SECRET,
                redirect_uri=settings.REDIRECT_URL,
                scope=settings.SCOPE
            ))
            logger.info("SpotifyService initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize SpotifyService: {str(e)}")
            raise

    def _map_artist(self, item: Dict) -> Optional[SpotifyArtist]:
        try:
            return SpotifyArtist(
                id=item['id'], name=item['name'], genres=item.get('genres', []),
                popularity=item.get('popularity', 0), uri=item['uri']
            )
        except (KeyError, TypeError) as e:
            logger.warning(f"Skipping malformed artist: {str(e)}")
            return None

    def _map_track(self, item: Dict, artist_metadata: Dict[str, SpotifyArtist] = None) -> Optional[SpotifyTrack]:
        try:
            t = item.get('track', item)
            # Link genres from enriched artists if provided
            track_genres = []
            if artist_metadata:
                for a_id in [a['id'] for a in t['artists']]:
                    if a_id in artist_metadata:
                        track_genres.extend(artist_metadata[a_id].genres)
            
            return SpotifyTrack(
                id=t['id'], name=t['name'],
                artist_names=[a['name'] for a in t['artists']],
                artist_ids=[a['id'] for a in t['artists']],
                album_name=t['album']['name'], 
                genres=list(set(track_genres)),
                popularity=t['popularity'], uri=t['uri'],
                preview_url=t.get('preview_url')
            )
        except (KeyError, TypeError) as e:
            logger.warning(f"Skipping malformed track: {str(e)}")
            return None

    async def _safe_fetch(self, func, *args, **kwargs) -> Any:
        try:
            return await asyncio.to_thread(func, *args, **kwargs)
        except Exception as e:
            logger.error(f"Spotify API error in {func.__name__}: {str(e)}")
            return None

    async def get_current_user_profile(self) -> Dict[str, Any]:
        """
        authenticated user's profile.
        """
        return await self._safe_fetch(self.sp.current_user)

    async def get_user_dna(self) -> TasteProfile:
        logger.info("Initiating Resilient Parallel DNA Extraction")
        

        ranges = ['short_term', 'medium_term', 'long_term']
        tasks = [self._safe_fetch(self.sp.current_user_top_artists, time_range=r, limit=50) for r in ranges]
        tasks += [self._safe_fetch(self.sp.current_user_top_tracks, time_range=r, limit=50) for r in ranges]
        tasks += [
            self._safe_fetch(self.sp.current_user_recently_played, limit=50),
            self._safe_fetch(self.sp.current_user_saved_tracks, limit=50),
            self._safe_fetch(self.sp.current_user_followed_artists, limit=50),
            self._safe_fetch(self.sp.current_user_saved_albums, limit=50),
            self._safe_fetch(self.sp.current_user)
        ]

        results = await asyncio.gather(*tasks)
        

        raw_artists = []
        raw_tracks = []
        user_info = results[-1] or {}


        for res in results[0:3]: 
            if res: raw_artists.extend(res.get('items', []))
        for res in results[3:6]: 
            if res: raw_tracks.extend(res.get('items', []))
        

        if results[6]: raw_tracks.extend([item['track'] for item in results[6].get('items', []) if 'track' in item])
        if results[7]: raw_tracks.extend([item['track'] for item in results[7].get('items', []) if 'track' in item])
        if results[8] and 'artists' in results[8]: raw_artists.extend(results[8]['artists'].get('items', []))
        if results[9]:
            for album_item in results[9].get('items', []): raw_artists.extend(album_item.get('album', {}).get('artists', []))


        unique_ids = {a['id'] for a in raw_artists if a and 'id' in a}
        for t in raw_tracks:
            if t and 'artists' in t:
                for a in t['artists']: unique_ids.add(a['id'])
        
        id_list = list(unique_ids)
        enriched_raw = []
        for i in range(0, len(id_list), 50):
            batch_ids = id_list[i:i+50]
            batch_res = await self._safe_fetch(self.sp.artists, batch_ids)
            if batch_res: enriched_raw.extend(batch_res.get('artists', []))

        unique_artists = {a['id']: mapped for a in enriched_raw if a and (mapped := self._map_artist(a))}
        unique_tracks = {t['id']: mapped for t in raw_tracks if t and (mapped := self._map_track(t, unique_artists))}

        all_genres = [g for a in unique_artists.values() for g in a.genres]
        genres_count = dict(Counter(all_genres))
        global_genres = [g for g, _ in sorted(genres_count.items(), key=lambda x: x[1], reverse=True)[:75]]
        
        profile = TasteProfile(
            user_id=user_info.get('id', 'unknown'),
            top_artists=list(unique_artists.values()),
            top_tracks=list(unique_tracks.values()),
            genres_frequency=genres_count,
            global_genres=global_genres,
            avg_popularity=sum(t.popularity for t in unique_tracks.values()) / len(unique_tracks) if unique_tracks else 0
        )
        
        logger.info(f"DNA Extraction complete: {len(unique_artists)} artists, {len(unique_tracks)} tracks, {len(global_genres)} global genres.")
        return profile




    async def create_vibe_playlist(self, name: str, description: str, track_uris: List[str]) -> Dict[str, Any]:
        """
        Creates a private Spotify playlist and adds tracks.
        """
        try:
            user_info = await self._safe_fetch(self.sp.me)
            if not user_info or 'id' not in user_info:
                raise Exception("Failed to fetch user ID for playlist creation")
            
            user_id = user_info['id']
            logger.info(f"Creating playlist for user ID: {user_id}")

            playlist = await self._safe_fetch(
                self.sp.user_playlist_create,
                user=user_id,
                name=name,
                public=False,
                collaborative=False,
                description=description
            )
            
            if not playlist:
                raise Exception("Failed to create playlist object")

            if track_uris:
                await self._safe_fetch(
                    self.sp.playlist_add_items,
                    playlist_id=playlist['id'],
                    items=track_uris
                )
            
            logger.info(f"Playlist created successfully: {playlist['id']}")
            return playlist
        except Exception as e:
            logger.error(f"Playlist creation failed: {str(e)}")
            return {}

    async def upload_playlist_cover(self, playlist_id: str, image_bytes: bytes):
        """

        Requires JPEG format and < 256KB.
        """
        try:
            img = Image.open(io.BytesIO(image_bytes))
            
            if img.mode != 'RGB':
                img = img.convert('RGB')
                
            img.thumbnail((640, 640))
            
            img_byte_arr = io.BytesIO()
            quality = 90
            while True:
                img_byte_arr.seek(0)
                img_byte_arr.truncate(0)
                img.save(img_byte_arr, format='JPEG', quality=quality)
                if img_byte_arr.tell() < 256000 or quality < 10:
                    break
                quality -= 10
            
            b64_img = base64.b64encode(img_byte_arr.getvalue()).decode('utf-8')
            
            await self._safe_fetch(
                self.sp.playlist_upload_cover_image,
                playlist_id=playlist_id,
                image_b64=b64_img
            )
            logger.info(f"Cover image uploaded to playlist: {playlist_id}")
            return True
        except Exception as e:
            logger.error(f"Cover upload failed: {str(e)}")
            return False
