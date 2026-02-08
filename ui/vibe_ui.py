import streamlit as st
import streamlit.components.v1 as components
import os
import sys
from PIL import Image
import io

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ui.api_client import VibeAPIClient

st.set_page_config(
    page_title="Vibe",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
    <style>
    [data-testid="stSidebar"] {
        display: none;
    }
    .main {
        background-color: #0e1117;
        color: #ffffff;
    }
    .stButton>button {
        border-radius: 20px;
        padding: 10px 25px;
        border: 1px solid #1db954;
        background-color: transparent;
        color: white;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        background-color: #1db954;
        border-color: #1db954;
        transform: scale(1.05);
    }
    .stProgress > div > div > div > div {
        background-image: linear-gradient(to right, #1db954, #1ed760);
    }
    .card {
        padding: 2rem;
        border-radius: 15px;
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        margin-bottom: 2rem;
    }
    h1, h2, h3 {
        font-family: 'Inter', sans-serif;
        font-weight: 700;
    }
    .pill {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 50px;
        background: rgba(29, 185, 84, 0.1);
        border: 1px solid rgba(29, 185, 84, 0.3);
        color: #1ed760;
        margin-right: 8px;
        margin-bottom: 8px;
        font-size: 0.85rem;
    }
    .mood-container {
        border-left: 4px solid #1db954;
        padding-left: 1.5rem;
        margin: 1.5rem 0;
    }
    </style>
""", unsafe_allow_html=True)

if 'step' not in st.session_state:
    st.session_state.step = 'home'

def clear_vibe_state():
    keys = ['uploaded_image', 'extraction', 'final_tracks', 'playlist_url', 'playlist_id', 'user_zones']
    for k in keys:
        if k in st.session_state:
            del st.session_state[k]

def show_home():
    if 'user' not in st.session_state or 'user_zones' not in st.session_state:
        with st.spinner("Tuning the vibe..."):
            if 'user' not in st.session_state:
                try:
                    st.session_state.user = VibeAPIClient.get_me()
                except Exception as e:
                    st.title("Welcome to Vibe")
                    st.write("Tune into your visual inspiration. Please login with Spotify to start crafting your DNA.")
                    
                    auth_url = VibeAPIClient.get_auth_url()
                    st.link_button("Login with Spotify", auth_url, type="primary")
                    st.info("After agreeing to permissions, you will be redirected back here.")
                    st.stop()
            
            if 'user_zones' not in st.session_state:
                try:
                    user = st.session_state.user
                    st.session_state.user_zones = VibeAPIClient.get_zones(user['id'])
                except:
                    st.session_state.user_zones = []

    user = st.session_state.user
    st.title(f"Vibe")
    st.write(f"Hey {user['display_name']}! Turn your visual inspiration into your next favorite playlist.")
    
    has_dna = len(st.session_state.user_zones) > 0

    if not has_dna:
        st.markdown(f"""
            <div class="card" style="margin-bottom: 0;">
                <h3 style="margin-top:0;">Your Musical DNA</h3>
                <p style="margin-bottom:1rem; opacity:0.8;">We haven't mapped your musical DNA yet! Let's build your Taste Zones to get started.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Map My Music DNA", key="btn_ingest_dna"):
            with st.status("Analyzing your Spotify library...", expanded=True) as status:
                try:
                    res = VibeAPIClient.ingest_dna()
                    st.session_state.user_zones = VibeAPIClient.get_zones(user['id'])
                    status.update(label="DNA Mapped!", state="complete")
                    st.rerun()
                except Exception as e:
                    st.error("Failed to map DNA. Try again later.")
                    status.update(label="Failed", state="error")
    else:
        st.markdown(f"""
            <div class="card" style="margin-bottom: 0;">
                <h3 style="margin-top:0;">Your Musical DNA</h3>
                <p style="margin-bottom:1rem; opacity:0.8;">We've mapped {len(st.session_state.user_zones)} unique taste zones based on what you love.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Refresh My Profile", key="btn_refresh_profile"):
            with st.status("Tuning the engine to your latest favorites...", expanded=False) as status:
                try:
                    res = VibeAPIClient.ingest_dna()
                    st.session_state.user_zones = VibeAPIClient.get_zones(user['id'])
                    status.update(label="DNA Refreshed!", state="complete")
                    st.success("Got it! We've updated your taste profile.")
                except Exception as e:
                    st.error("Something went wrong while refreshing your profile.")
                    status.update(label="Failed", state="error")

    if has_dna:
        st.divider()
        col1, col2 = st.columns([2, 1])
        with col1:
            st.subheader("Start a New Vibe")
            st.write("Upload an image that captures the atmosphere you're looking for.")
            uploaded_file = st.file_uploader("Drop an image here", type=["jpg", "jpeg", "png"], key="uploader_main")
            
            if uploaded_file is not None:
                image = Image.open(uploaded_file)
                st.session_state.uploaded_image = image
                st.session_state.step = 'searching'
                st.rerun()
    else:
        st.info("Once your DNA is mapped, you can start creating vibes from images.")

def show_searching():
    st.title("Crafting Your Vibe...")
    
    if 'uploaded_image' not in st.session_state or 'user' not in st.session_state:
        st.session_state.step = 'home'
        st.rerun()
        return


    st.image(st.session_state.uploaded_image, width=400)
    
    user_id = st.session_state.user['id']
    
    progress_bar = st.progress(0)
    status_placeholder = st.empty()
    
    try:
        if not st.session_state.get('user_zones'):
            status_placeholder.write("Checking your taste zones...")
            st.session_state.user_zones = VibeAPIClient.get_zones(user_id)
        
        progress_bar.progress(30)
        status_placeholder.write("Feeling the aesthetic of your image...")
        extraction = VibeAPIClient.analyze_image(st.session_state.uploaded_image, st.session_state.user_zones)
        st.session_state.extraction = extraction
        
        progress_bar.progress(60)
        status_placeholder.write("Finding the perfect tracks in your DNA...")
        final_tracks = VibeAPIClient.search_and_rank(extraction, st.session_state.user_zones)
        st.session_state.final_tracks = final_tracks
        
        progress_bar.progress(100)
        st.session_state.step = 'results'
        st.rerun()
        
    except Exception as e:
        st.error("Something went wrong. Let's try again.")
        if st.button("Back to Start", key="btn_fail_back"):
            st.session_state.step = 'home'
            st.rerun()

def show_results():
    if 'extraction' not in st.session_state or 'final_tracks' not in st.session_state:
        st.session_state.step = 'home'
        st.rerun()
        return

    extraction = st.session_state.extraction
    final_tracks = st.session_state.final_tracks
    
    st.title(extraction.aesthetic.playlist_title)
    st.write(f"Inspired by your image and your '{extraction.aesthetic.temporal_anchor}' taste.")

    col_img, col_info = st.columns([1, 2])
    with col_img:
        st.image(st.session_state.uploaded_image)
    
    with col_info:
        st.markdown(f"""
            <div class="mood-container">
                <h3 style="margin-bottom:0.5rem; color:#1db954;">The Mood</h3>
                <p style="font-size:1.2rem; font-style:italic; opacity:0.9;">"{extraction.search_query}"</p>
            </div>
        """, unsafe_allow_html=True)
        
        st.write("**Aesthetic Palette**")
        pills_html = "".join([f'<span class="pill">{k}</span>' for k in extraction.aesthetic.keywords[:8]])
        st.markdown(f'<div>{pills_html}</div>', unsafe_allow_html=True)
    st.divider()
    st.subheader("Your Curated Selection")
    
    selected_uris = []
    for t in final_tracks:
        check_key = f"check_{t.id}"
        if check_key not in st.session_state:
            st.session_state[check_key] = True
            
        cols = st.columns([0.1, 0.4, 0.3, 0.2])
        with cols[0]:
            is_checked = st.checkbox("", key=check_key)
            if is_checked:
                selected_uris.append(t.uri)
        with cols[1]:
            st.markdown(f"**{t.name}**")
            st.caption(", ".join(t.artists))
        with cols[2]:
            st.write(t.album)
        with cols[3]:
            st.markdown(f"[Preview]({t.external_url})")

    st.write("")
    if st.button("Save this Vibe to Spotify", type="primary", key="btn_create_playlist"):
        if not selected_uris:
            st.error("Pick at least one track to save.")
            return

        with st.status("Creating your private playlist...", expanded=False) as status:
            try:
                desc = f"A custom vibe. Theme: {extraction.search_query}."
                res = VibeAPIClient.create_playlist(
                    name=extraction.aesthetic.playlist_title,
                    description=desc,
                    track_uris=selected_uris,
                    image=st.session_state.uploaded_image
                )
                
                if res['status'] == 'success':
                    st.session_state.playlist_url = res['playlist_url']
                    st.session_state.playlist_id = res['playlist_id']
                    status.update(label="It's live!", state="complete")
                    st.session_state.step = 'success'
                    st.rerun()
                else:
                    status.update(label="Couldn't save it", state="error")
            except Exception as e:
                st.error("Failed to create the playlist.")
                status.update(label="Error", state="error")

    if st.button("Try a Different Image", key="btn_new_search"):
        clear_vibe_state()
        st.session_state.step = 'home'
        st.rerun()

def show_success():
    if 'playlist_url' not in st.session_state:
        st.session_state.step = 'home'
        st.rerun()
        return

    st.balloons()
    st.title("Your Vibe is Ready!")
    st.write(f"We've sent '{st.session_state.extraction.aesthetic.playlist_title}' to your Spotify.")
    
    st.markdown(f'[Listen Now on Spotify]({st.session_state.playlist_url})')
    
    embed_url = f"https://open.spotify.com/embed/playlist/{st.session_state.playlist_id}?utm_source=generator"
    components.html(f"""
        <iframe style="border-radius:12px" src="{embed_url}" width="100%" height="352" frameBorder="0" allowfullscreen="" allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture" loading="lazy"></iframe>
    """, height=400)

    if st.button("Create Another One", key="btn_restart_success"):
        clear_vibe_state()
        st.session_state.step = 'home'
        st.rerun()

def main():
    if st.session_state.step == 'home':
        show_home()
    elif st.session_state.step == 'searching':
        show_searching()
    elif st.session_state.step == 'results':
        show_results()
    elif st.session_state.step == 'success':
        show_success()

if __name__ == "__main__":
    main()
