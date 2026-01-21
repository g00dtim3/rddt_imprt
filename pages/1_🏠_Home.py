"""
Home page - Main file processing interface
"""
import streamlit as st
import tempfile
from pathlib import Path
import time
from datetime import datetime
from core.config import Config
from core.brandwatch_io import BrandwatchFileHandler
from core.reddit_client import RedditClient
from core.cache import RedditCache
from core.enricher import RedditEnricher
from utils.credentials import CredentialManager
from utils.logging import ActivityLogger

# Page config
st.set_page_config(
    page_title="Home - Reddit Enricher",
    page_icon="🏠",
    layout="wide"
)

# Initialize session state
if 'file_handler' not in st.session_state:
    st.session_state.file_handler = None
if 'file_analysis' not in st.session_state:
    st.session_state.file_analysis = None
if 'processing_complete' not in st.session_state:
    st.session_state.processing_complete = False
if 'enriched_rows' not in st.session_state:
    st.session_state.enriched_rows = None
if 'enriched_df' not in st.session_state:
    st.session_state.enriched_df = None
if 'activity_logger' not in st.session_state:
    st.session_state.activity_logger = ActivityLogger()
if 'processing_stats' not in st.session_state:
    st.session_state.processing_stats = None

# Page header
st.title("🏠 Reddit Data Enrichment")

# Check credentials
cred_manager = CredentialManager()
credentials = cred_manager.load_credentials()

if not credentials and not Config.has_reddit_credentials():
    st.error("❌ Reddit API credentials not configured. Please go to Settings to configure.")
    st.stop()

# File upload section
st.header("📤 Upload File")

uploaded_file = st.file_uploader(
    "Upload your Brandwatch export",
    type=['xlsx', 'xls', 'csv'],
    help="Supported formats: XLSX, XLS, CSV"
)

if uploaded_file is not None:
    # Save uploaded file to temporary location
    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp_file:
        tmp_file.write(uploaded_file.getvalue())
        tmp_path = Path(tmp_file.name)

    # Create file handler
    if st.session_state.file_handler is None or st.session_state.file_handler.file_path != tmp_path:
        st.session_state.file_handler = BrandwatchFileHandler(tmp_path)
        st.session_state.file_analysis = None
        st.session_state.processing_complete = False

    st.success(f"✅ File loaded: {uploaded_file.name}")

    # Analyze file
    if st.session_state.file_analysis is None:
        with st.spinner("Analyzing file..."):
            st.session_state.file_analysis = st.session_state.file_handler.analyze_file()

    if st.session_state.file_analysis:
        analysis = st.session_state.file_analysis

        # Display file analysis
        st.header("📊 File Analysis")

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Rows", f"{analysis.total_rows:,}")
        with col2:
            st.metric("Reddit URLs Found", f"{analysis.reddit_urls_found:,}")
        with col3:
            st.metric("Unique Posts", f"{analysis.unique_posts:,}")
        with col4:
            st.metric("Comments", f"{analysis.unique_comments:,}")

        if analysis.invalid_urls > 0:
            st.warning(f"⚠️ {analysis.invalid_urls} invalid/missing URLs found")

        # Estimated time
        st.info(f"⏱️ Estimated processing time: {analysis.estimated_time_min}-{analysis.estimated_time_max} minutes (using batch optimization)")

        # URL column detection
        st.subheader("🔍 URL Column Detection")
        st.write(f"Detected URL column: **{analysis.url_column}**")

        if analysis.sample_urls:
            st.write("Sample URLs:")
            for url in analysis.sample_urls[:3]:
                st.write(f"• {url}")

        # Processing options
        st.subheader("⚙️ Processing Options")

        col1, col2 = st.columns(2)
        with col1:
            fetch_author_karma = st.checkbox(
                "Fetch author karma",
                value=True,
                help="Fetch author karma (slower, +1 req per author)"
            )
        with col2:
            use_cache = st.checkbox(
                "Use cached data if available",
                value=True,
                help="Use cached data from previous runs (24h TTL)"
            )

        # Start enrichment button
        if not st.session_state.processing_complete:
            if st.button("🚀 Start Enrichment", type="primary", use_container_width=True):
                # Create Reddit client
                if credentials:
                    reddit_client = RedditClient(
                        client_id=credentials['client_id'],
                        client_secret=credentials['client_secret'],
                        user_agent=credentials['user_agent'],
                        cache=RedditCache() if use_cache else None
                    )
                else:
                    reddit_client = RedditClient(
                        client_id=Config.REDDIT_CLIENT_ID,
                        client_secret=Config.REDDIT_CLIENT_SECRET,
                        user_agent=Config.REDDIT_USER_AGENT,
                        cache=RedditCache() if use_cache else None
                    )

                # Create enricher
                enricher = RedditEnricher(
                    reddit_client=reddit_client,
                    file_handler=st.session_state.file_handler,
                    fetch_author_karma=fetch_author_karma,
                    use_cache=use_cache
                )

                # Progress display
                st.header("⏳ Processing")

                progress_bar = st.progress(0)
                status_text = st.empty()
                stats_container = st.container()

                # Progress callback
                def progress_callback(current, total, stats):
                    progress = current / total if total > 0 else 0
                    progress_bar.progress(progress)
                    status_text.text(f"Processing: {current:,} / {total:,} URLs ({progress*100:.1f}%)")

                    with stats_container:
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("✅ Successful", f"{stats.successful:,}")
                        with col2:
                            st.metric("❌ Deleted", f"{stats.deleted_posts + stats.deleted_comments:,}")
                        with col3:
                            st.metric("🔒 Private", f"{stats.private_subreddits:,}")
                        with col4:
                            st.metric("⚠️ Errors", f"{stats.errors:,}")

                # Run enrichment
                with st.spinner("Enriching data..."):
                    start_time = time.time()
                    st.session_state.enriched_rows = enricher.enrich(progress_callback)
                    st.session_state.processing_stats = enricher.stats
                    elapsed_time = time.time() - start_time

                # Mark as complete
                st.session_state.processing_complete = True

                # Generate enriched dataframe
                st.session_state.enriched_df = st.session_state.file_handler.enrich_dataframe(
                    st.session_state.enriched_rows
                )

                st.success(f"✅ Enrichment complete! (took {elapsed_time/60:.1f} minutes)")

                # Force rerun to show results
                st.rerun()

        # Show results if processing is complete
        if st.session_state.processing_complete and st.session_state.processing_stats:
            stats = st.session_state.processing_stats

            st.header("✅ Enrichment Complete!")

            # Final statistics
            col1, col2, col3, col4, col5 = st.columns(5)
            with col1:
                st.metric("✅ Successful", f"{stats.successful:,}", f"{stats.success_rate:.1f}%")
            with col2:
                st.metric("❌ Deleted", f"{stats.deleted_posts + stats.deleted_comments:,}")
            with col3:
                st.metric("🔒 Private", f"{stats.private_subreddits:,}")
            with col4:
                st.metric("⚠️ Errors", f"{stats.errors:,}")
            with col5:
                st.metric("💾 Cache Hits", f"{stats.cache_hits:,}", f"{stats.cache_hit_rate:.1f}%")

            elapsed = stats.elapsed_time
            if elapsed:
                st.info(f"⏱️ Total time: {elapsed/60:.1f} minutes")

            # Download buttons
            st.subheader("📥 Download Results")

            col1, col2 = st.columns(2)

            with col1:
                # Generate enriched file
                output_path = Path(tempfile.gettempdir()) / f"enriched_{uploaded_file.name}"
                st.session_state.file_handler.save_enriched_file(
                    st.session_state.enriched_df,
                    output_path
                )

                with open(output_path, 'rb') as f:
                    st.download_button(
                        label="📥 Download Enriched File (.xlsx)",
                        data=f.read(),
                        file_name=f"enriched_{uploaded_file.name}",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )

            with col2:
                # Generate error report if there are errors
                if stats.errors > 0 or stats.deleted_posts > 0 or stats.deleted_comments > 0:
                    error_path = Path(tempfile.gettempdir()) / "error_report.csv"
                    st.session_state.file_handler.save_error_report(
                        st.session_state.enriched_rows,
                        error_path
                    )

                    with open(error_path, 'rb') as f:
                        st.download_button(
                            label="📥 Download Error Report (.csv)",
                            data=f.read(),
                            file_name="error_report.csv",
                            mime="text/csv",
                            use_container_width=True
                        )

            # Process another file button
            if st.button("🔄 Process Another File", use_container_width=True):
                st.session_state.file_handler = None
                st.session_state.file_analysis = None
                st.session_state.processing_complete = False
                st.session_state.enriched_rows = None
                st.session_state.enriched_df = None
                st.session_state.processing_stats = None
                st.rerun()

else:
    st.info("👆 Upload a file to get started")
