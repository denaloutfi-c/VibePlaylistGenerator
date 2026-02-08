# Vibe

Vibe is a simple tool that turns your images into Spotify playlists. It looks at the mood of your photo and finds the right music from your library to match it. By using smart analysis and your personal listening history, Vibe creates a curated soundtrack for any moment.

## The Impact

Modern music apps often give you the same songs over and over. Vibe changes this by using your photos as inspiration. It translates the feeling of a visual moment—like a quiet morning or a busy street—into a playlist that actually fits the scene while still playing the music you love.

## The Procedure: From Vision to Sound

The process is straightforward:

1. **Login**: Connect your Spotify account.
2. **DNA Map**: The app analyzes your history and groups your music into "Taste Zones."
3. **Upload**: Pick an image that represents the mood you want.
4. **Analysis**: The engine extracts the mood and key visual elements from your photo.
5. **Search**: The system looks for tracks in three different "pools" to find the best matches.
6. **Rank**: Each track is scored to make sure it fits both the image and your taste.
7. **Save**: Review the results and save the new playlist directly to Spotify.

## Technical Engine: Pooling & Ranking

Vibe uses a "Triple-Pool" strategy to find music. Each pool has its own way of ranking tracks to ensure the best results:

*   **Pool 1: Global Aesthetic Match**: This pool searches the entire Spotify library for tracks that match the image's mood. These tracks are ranked using **Gemini AI**, which compares the song's vibe to the visual description of your photo.
*   **Pool 2: Taste Zone Proximity**: This pool pulls music from your pre-defined Taste Zones. Tracks are ranked by **Popularity Proximity**—we match songs that fit the typical "popularity level" of that specific musical cluster.
*   **Pool 3: Representative DNA**: This pool looks at your most recent and frequent artists. Ranking is based on **Recency and Frequency**, ensuring your current favorites are always considered.

The final selection is a mix of these three pools, giving you a balance of new discoveries and familiar favorites.

## Key Features

*   **Musical DNA (Taste Zones)**:  K-Means clustering of your Spotify data to understand your distinct musical sub-personalities.
*   **Dynamic VLM Extraction**: High-precision image analysis using the latest vision-language models to handle complex aesthetics.
*   **Dark UI**: A professional, responsive interface built with Streamlit, featuring glassmorphism and modern pill-based design aesthetics.
*   **Vector Persistence**: Integration with Pinecone to store and manage your musical DNA for fast, recurring retrieval.
*   **Scalable Architecture**: A fully dockerized stack separating the FastAPI backend from the Streamlit frontend.

## How to Run

Vibe is fully containerized for a one-command setup.

### Prerequisites
*   Docker and Docker Compose
*   Spotify Developer Credentials (CLIENT_ID, CLIENT_SECRET)
*   Gemini API Key
*   Pinecone API Key

### Configuration
1. Clone the repository.
2. Create a `.env` file in the root directory based on the project requirements.
3. Ensure your Spotify Redirect URI is set to: `http://localhost:8000/api/auth/callback`

### Execution
Run the following command in the root directory:

```bash
docker-compose up --build
```

Access the UI at: http://localhost:8501
Access the API Documentation at: http://localhost:8000/docs

## Note
This is version 1 of the Vibe project. I am currently working on enhancing the features and improving the engine's accuracy in future updates.
