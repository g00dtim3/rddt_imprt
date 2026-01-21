"""
Settings page - Configuration and credentials management
"""
import streamlit as st
from core.config import Config
from core.cache import RedditCache
from utils.credentials import CredentialManager
from core.reddit_client import RedditClient

# Page config
st.set_page_config(
    page_title="Settings - Reddit Enricher",
    page_icon="⚙️",
    layout="wide"
)

# Initialize
cred_manager = CredentialManager()

# Page header
st.title("⚙️ Settings")

# Reddit API Credentials Section
st.header("🔑 Reddit API Credentials")

st.markdown("""
To use this tool, you need Reddit API credentials. Follow these steps:

1. Go to [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps)
2. Click "Create App" or "Create Another App"
3. Select "script" as the app type
4. Fill in the form:
   - **name**: Any name (e.g., "Reddit Enricher")
   - **redirect uri**: http://localhost:8080 (required but not used)
5. Click "Create app"
6. Copy your **client ID** (under the app name) and **client secret**
""")

# Load existing credentials
existing_creds = cred_manager.load_credentials()

# Credential form
with st.form("credentials_form"):
    client_id = st.text_input(
        "Client ID",
        value=existing_creds['client_id'] if existing_creds else "",
        help="Your Reddit app client ID"
    )

    client_secret = st.text_input(
        "Client Secret",
        value=existing_creds['client_secret'] if existing_creds else "",
        type="password",
        help="Your Reddit app client secret"
    )

    user_agent = st.text_input(
        "User Agent",
        value=existing_creds['user_agent'] if existing_creds else "RedditEnricher/1.0",
        help="User agent string (e.g., RedditEnricher/1.0 by /u/yourusername)"
    )

    col1, col2 = st.columns(2)

    with col1:
        submit_button = st.form_submit_button("💾 Save Credentials", use_container_width=True)

    with col2:
        test_button = st.form_submit_button("🔍 Test Connection", use_container_width=True)

    if submit_button:
        if client_id and client_secret and user_agent:
            # Save credentials
            cred_manager.save_credentials(client_id, client_secret, user_agent)
            Config.set_reddit_credentials(client_id, client_secret, user_agent)
            st.success("✅ Credentials saved successfully!")
            st.rerun()
        else:
            st.error("❌ Please fill in all fields")

    if test_button:
        if client_id and client_secret and user_agent:
            with st.spinner("Testing connection..."):
                try:
                    reddit_client = RedditClient(
                        client_id=client_id,
                        client_secret=client_secret,
                        user_agent=user_agent
                    )
                    success, error = reddit_client.test_connection()

                    if success:
                        st.success("✅ Connection successful!")
                    else:
                        st.error(f"❌ Connection failed: {error}")
                except Exception as e:
                    st.error(f"❌ Connection failed: {str(e)}")
        else:
            st.error("❌ Please fill in all fields")

# Status indicator
if existing_creds:
    st.info("✅ Credentials are configured and encrypted")
else:
    st.warning("⚠️ No credentials configured")

# Cache Settings Section
st.header("🗄️ Cache Settings")

cache = RedditCache()
cache_stats = cache.get_stats()

st.markdown(f"""
**Cache Location:** `{Config.CACHE_DB_PATH}`

**Cache TTL:** {Config.CACHE_TTL / 3600:.0f} hours

**Current Cache:**
- Posts: {cache_stats['posts']:,}
- Comments: {cache_stats['comments']:,}
- Subreddits: {cache_stats['subreddits']:,}
- Authors: {cache_stats['authors']:,}
- Total entries: {cache_stats['total_entries']:,}
- Database size: {cache_stats['db_size_mb']:.2f} MB
""")

col1, col2 = st.columns(2)

with col1:
    if st.button("🧹 Clear Expired Cache", use_container_width=True):
        with st.spinner("Clearing expired cache..."):
            cache.clear_expired()
            st.success("✅ Expired cache entries cleared!")
            st.rerun()

with col2:
    if st.button("🗑️ Clear All Cache", use_container_width=True, type="secondary"):
        with st.spinner("Clearing all cache..."):
            cache.clear_all()
            st.success("✅ All cache cleared!")
            st.rerun()

# Processing Settings Section
st.header("📊 Processing Settings")

st.markdown("""
Default settings for enrichment processing:

- **Requests per minute:** 60 (Reddit API limit)
- **Batch size:** 100 posts per request
- **Checkpoint interval:** Every 100 records
- **Max retries:** 3 attempts
""")

st.info("💡 These settings are optimized for Reddit's API rate limits and cannot be changed to avoid account suspension.")

# Data Directory Info
st.header("📁 Data Directory")

st.markdown(f"""
Application data is stored in: `{Config.DATA_DIR}`

This directory contains:
- Cached Reddit data (`cache.db`)
- Encrypted credentials (`credentials.enc`)
- Application logs (`logs/`)
""")

if st.button("🗂️ Open Data Directory", use_container_width=True):
    st.code(str(Config.DATA_DIR), language="bash")
    st.info("Copy the path above to open it in your file explorer")
