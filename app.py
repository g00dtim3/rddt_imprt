"""
Reddit Data Enrichment Tool - Main Application
"""
import streamlit as st
from utils.credentials import CredentialManager
from core.config import Config

# Page config
st.set_page_config(
    page_title="Reddit Data Enricher",
    page_icon="🔴",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'credentials_manager' not in st.session_state:
    st.session_state.credentials_manager = CredentialManager()

if 'credentials_loaded' not in st.session_state:
    st.session_state.credentials_loaded = False

# Load credentials if available
if not st.session_state.credentials_loaded:
    creds = st.session_state.credentials_manager.load_credentials()
    if creds:
        Config.set_reddit_credentials(
            creds['client_id'],
            creds['client_secret'],
            creds['user_agent']
        )
        st.session_state.credentials_loaded = True

# Main page
st.title("🔴 Reddit Data Enrichment Tool")

st.markdown("""
## Welcome to the Reddit Data Enrichment Tool

This tool enriches Brandwatch social media exports containing Reddit URLs by fetching complete post/comment data via the Reddit API (PRAW).

### Features

- **High-volume processing** optimized for 10,000+ rows
- **Smart caching** to speed up repeated runs
- **Batch fetching** to minimize API calls
- **Real-time progress** tracking
- **Error handling** for deleted posts, private subreddits, etc.

### Quick Start

1. **Configure Reddit API Credentials** (Settings page)
   - Go to [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps)
   - Create a new app (script type)
   - Copy your client ID and secret

2. **Upload Your Brandwatch Export** (Home page)
   - XLSX, XLS, or CSV format
   - Should contain Reddit URLs

3. **Start Enrichment**
   - Review file analysis
   - Click "Start Enrichment"
   - Download results when complete

### Navigation

Use the sidebar to navigate between pages:

- **🏠 Home**: Upload and process files
- **⚙️ Settings**: Configure API credentials and preferences
- **❓ Help**: Setup guide and FAQ

---
""")

# Check credentials status
if Config.has_reddit_credentials():
    st.success("✅ Reddit API credentials configured")
else:
    st.warning("⚠️ Reddit API credentials not configured. Please go to Settings to configure.")

st.markdown("""
### Ready to get started?

Click on **🏠 Home** in the sidebar to upload your first file!
""")
