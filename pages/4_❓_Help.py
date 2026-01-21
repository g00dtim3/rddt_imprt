"""
Help page - Documentation and FAQ
"""
import streamlit as st

# Page config
st.set_page_config(
    page_title="Help - Reddit Enricher",
    page_icon="❓",
    layout="wide"
)

# Page header
st.title("❓ Help & Documentation")

# Quick Start Guide
st.header("🚀 Quick Start Guide")

st.markdown("""
### Step 1: Set Up Reddit API Credentials

1. Go to [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps)
2. Click **"Create App"** or **"Create Another App"**
3. Fill in the form:
   - **name**: "Reddit Enricher" (or any name)
   - **App type**: Select **"script"**
   - **description**: Optional
   - **about url**: Optional
   - **redirect uri**: `http://localhost:8080` (required but not used)
4. Click **"create app"**
5. Copy your credentials:
   - **Client ID**: The string under the app name (looks like `ABC123xyz`)
   - **Client Secret**: The longer string labeled "secret"
6. Go to the **Settings** page in this app and enter your credentials

### Step 2: Prepare Your File

Your file should be a Brandwatch export containing Reddit URLs. The tool supports:
- **XLSX** (Excel 2007+)
- **XLS** (Excel 97-2003)
- **CSV** (Comma-separated values)

The tool will automatically detect the column containing Reddit URLs (typically "Snippet" or "Full Text").

### Step 3: Upload and Process

1. Go to the **Home** page
2. Upload your file using the file uploader
3. Review the file analysis (number of URLs, estimated time, etc.)
4. Choose your processing options:
   - **Fetch author karma**: Get Reddit user karma (slower)
   - **Use cached data**: Use previously fetched data (faster)
5. Click **"Start Enrichment"**
6. Wait for processing to complete
7. Download the enriched file and error report (if any)

---
""")

# Features Section
st.header("✨ Features")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Optimization Features")
    st.markdown("""
    - **Batch Fetching**: Fetch 100 posts per API call
    - **Request Deduplication**: Group comments by post
    - **Smart Caching**: 24-hour cache with SQLite
    - **Rate Limit Management**: Automatic throttling
    - **Error Recovery**: Graceful handling of deleted/private content
    """)

with col2:
    st.subheader("Data Enrichment")
    st.markdown("""
    - **Post Data**: Title, text, score, upvotes, comments
    - **Comment Data**: Body, score, author, timestamp
    - **Author Data**: Username, karma (optional)
    - **Subreddit Data**: Name, subscriber count
    - **Metadata**: Post type, enrichment status, cache hits
    """)

# Performance Section
st.header("⚡ Performance")

st.markdown("""
### Processing Speed

The tool uses multiple optimization strategies to minimize API calls:

| File Size | Naive Approach | Optimized Approach | Time Saved |
|-----------|----------------|-------------------|------------|
| 800 rows | ~13 minutes | ~2-5 minutes | 60-75% |
| 5,000 rows | ~83 minutes | ~10-20 minutes | 75-85% |
| 10,000 rows | ~167 minutes | ~30-60 minutes | 70-80% |

### Cache Benefits

- **First run**: Full API fetch (slower)
- **Subsequent runs**: Cached data (10x faster)
- **Cache TTL**: 24 hours (configurable)
- **Cache hit rate**: Typically 40-70% on similar exports
""")

# FAQ Section
st.header("❓ Frequently Asked Questions")

with st.expander("What is Brandwatch and why do I need this tool?"):
    st.markdown("""
    **Brandwatch** is a social media monitoring platform. When you export Reddit mentions from Brandwatch,
    the data is limited due to licensing restrictions. Many fields are empty or show "Due to licensing
    restrictions, this mention cannot be downloaded."

    This tool fetches the complete data directly from Reddit's API to fill in those missing fields.
    """)

with st.expander("Do I need a Reddit account?"):
    st.markdown("""
    Yes, you need a Reddit account to create API credentials. However, you don't need a premium account -
    any free Reddit account will work.
    """)

with st.expander("Is this legal and within Reddit's terms of service?"):
    st.markdown("""
    Yes! This tool uses Reddit's official API (PRAW - Python Reddit API Wrapper) and respects all rate
    limits. It's designed for legitimate data enrichment purposes and follows Reddit's API terms of service.

    **Important**: Don't share your API credentials with others, and don't exceed the rate limits.
    """)

with st.expander("What happens to deleted or private content?"):
    st.markdown("""
    The tool handles these cases gracefully:

    - **Deleted posts/comments**: Marked as "deleted" in the enrichment status
    - **Private subreddits**: Marked as "private" in the enrichment status
    - **Banned subreddits**: Marked as "banned" in the enrichment status
    - **Suspended authors**: Partial data provided (no karma information)

    You'll receive an error report detailing all failures.
    """)

with st.expander("How does caching work?"):
    st.markdown("""
    The tool caches all Reddit API responses in a local SQLite database:

    - **Location**: `~/.reddit_enricher/cache.db`
    - **TTL**: 24 hours (default)
    - **What's cached**: Posts, comments, subreddits, author data
    - **Benefits**:
      - Faster re-runs on similar exports
      - Reduced API calls
      - Time savings of 40-70%

    You can clear the cache anytime from the Settings page.
    """)

with st.expander("Can I process multiple files at once?"):
    st.markdown("""
    The current version processes one file at a time. Each file is processed sequentially to respect
    Reddit's API rate limits.

    For very large files (10,000+ rows), the tool automatically manages the queue and provides real-time
    progress updates.
    """)

with st.expander("What if processing fails or my browser crashes?"):
    st.markdown("""
    Currently, if your browser session ends, you'll need to restart the enrichment. The tool saves progress
    every 100 records, but browser refresh will reset the session.

    **Tip**: For very large files, keep your browser tab open until completion. Processing happens in
    real-time within the Streamlit session.
    """)

with st.expander("How accurate are the estimated processing times?"):
    st.markdown("""
    Estimated times are based on:
    - Number of unique posts and comments
    - Batch optimization (100 posts per request)
    - Reddit's rate limit (60 requests/minute)
    - Average API response times

    Actual times may vary based on:
    - Network speed
    - Reddit API performance
    - Cache hit rate
    - Optional features (author karma)

    Estimates are typically accurate within ±30%.
    """)

with st.expander("What columns are added to the enriched file?"):
    st.markdown("""
    The tool enriches these Brandwatch columns:

    **For all content:**
    - Date
    - Author
    - Subreddit
    - Reddit Score
    - Full Text

    **For posts:**
    - Title
    - Reddit Score Upvote Ratio
    - Reddit Comments (count)
    - Subreddit Subscribers
    - Thread Author
    - Thread Created Date
    - Thread Id
    - Thread URL

    **For comments:**
    - (All post fields for parent post)
    - Comment body in Full Text
    - Comment score

    **Metadata columns:**
    - _Enrichment_Status
    - _Enrichment_Error
    - _Enrichment_Timestamp
    - _Reddit_Post_Type
    - _Is_Comment
    - _Cache_Hit
    """)

# Troubleshooting Section
st.header("🔧 Troubleshooting")

st.subheader("Connection Issues")

st.markdown("""
**Problem**: "Connection failed" when testing credentials

**Solutions**:
1. Verify your Client ID and Secret are correct
2. Make sure you selected "script" as app type (not "web app")
3. Check your internet connection
4. Try regenerating your API credentials
5. Wait a few minutes and try again (Reddit may be rate limiting)
""")

st.subheader("Processing Issues")

st.markdown("""
**Problem**: High number of errors or deleted content

**Explanation**: This is normal for older Reddit data. Many posts and comments get deleted over time.

**What to do**:
- Review the error report to understand what failed
- Check if the URLs in your export are valid
- Deleted content cannot be recovered (Reddit removes it permanently)
""")

st.subheader("Performance Issues")

st.markdown("""
**Problem**: Processing is very slow

**Solutions**:
1. Enable caching (Settings page)
2. Ensure author karma fetching is disabled for faster processing
3. Check your network connection
4. Verify you're not being rate limited by Reddit
5. Try processing during off-peak hours
""")

# Contact Section
st.header("📧 Need More Help?")

st.markdown("""
If you're still having issues:

1. Check the logs in `~/.reddit_enricher/logs/`
2. Review the error report from your enrichment run
3. Clear cache and try again (Settings page)
4. Verify your Reddit API credentials are still valid

For technical support or bug reports, please include:
- Error messages from the UI
- Relevant log entries
- Steps to reproduce the issue
- File size and format you're processing
""")
