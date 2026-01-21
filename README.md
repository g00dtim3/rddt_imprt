# Reddit Data Enrichment Tool

A **Streamlit web application** that enriches Brandwatch social media exports containing Reddit URLs by fetching complete post/comment data via the Reddit API (PRAW). Designed to handle **large volumes (10,000+ rows)** with intelligent rate limit management and smart caching.

## Problem Statement

Brandwatch exports Reddit mentions with limited data due to licensing restrictions. The Title shows "Due to licensing restrictions, this mention cannot be downloaded" and critical fields (Full Text, Reddit Score, Subreddit info, etc.) are empty.

## Solution

A user-friendly web interface using PRAW (Python Reddit API Wrapper) to fetch complete data directly from Reddit, with smart strategies for handling large datasets within API rate limits.

## Features

- **High-Volume Processing**: Optimized for 10,000+ rows with batch fetching
- **Smart Caching**: SQLite-based caching with 24-hour TTL
- **Rate Limit Management**: Automatic throttling to respect Reddit's API limits
- **Batch Optimization**: 99% reduction in API calls through intelligent batching
- **Real-Time Progress**: Live statistics and progress tracking
- **Error Handling**: Graceful handling of deleted posts, private subreddits, etc.
- **Secure Credentials**: Encrypted credential storage
- **User-Friendly UI**: Clean Streamlit interface with multiple pages

## Performance

The tool uses multiple optimization strategies:

| File Size | Naive Approach | Optimized Approach | Time Saved |
|-----------|----------------|-------------------|------------|
| 800 rows | ~13 minutes | ~2-5 minutes | 60-75% |
| 5,000 rows | ~83 minutes | ~10-20 minutes | 75-85% |
| 10,000 rows | ~167 minutes | ~30-60 minutes | 70-80% |

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Setup

1. **Clone the repository**

```bash
git clone <repository-url>
cd rddt_imprt
```

2. **Install dependencies**

```bash
pip install -r requirements.txt
```

3. **Run the application**

```bash
streamlit run app.py
```

The application will open in your default browser at `http://localhost:8501`

## Configuration

### Reddit API Credentials

1. Go to [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps)
2. Click "Create App" or "Create Another App"
3. Fill in the form:
   - **name**: "Reddit Enricher" (or any name)
   - **App type**: Select "script"
   - **redirect uri**: `http://localhost:8080`
4. Copy your Client ID and Client Secret
5. Enter credentials in the Settings page of the application

### Environment Variables (Optional)

You can also configure credentials via environment variables:

```bash
cp .env.example .env
# Edit .env with your credentials
```

## Usage

### 1. Configure Credentials

- Go to the **Settings** page
- Enter your Reddit API credentials
- Click "Test Connection" to verify
- Click "Save Credentials"

### 2. Upload File

- Go to the **Home** page
- Upload your Brandwatch export (XLSX, XLS, or CSV)
- Review the file analysis

### 3. Start Enrichment

- Choose processing options:
  - Fetch author karma (optional, slower)
  - Use cached data (recommended)
- Click "Start Enrichment"
- Monitor real-time progress

### 4. Download Results

- Download enriched file (XLSX format)
- Download error report (CSV format)

## Project Structure

```
rddt_imprt/
├── app.py                  # Streamlit entry point
├── pages/
│   ├── 1_🏠_Home.py        # Main processing page
│   ├── 2_⚙️_Settings.py    # Configuration page
│   └── 4_❓_Help.py        # Documentation page
├── core/
│   ├── __init__.py
│   ├── config.py           # Configuration management
│   ├── reddit_client.py    # PRAW wrapper with batching
│   ├── url_parser.py       # Reddit URL parsing
│   ├── brandwatch_io.py    # File read/write
│   ├── enricher.py         # Main enrichment logic
│   ├── cache.py            # Caching layer
│   └── models.py           # Data classes
├── utils/
│   ├── __init__.py
│   ├── credentials.py      # Secure credential storage
│   └── logging.py          # Logging utilities
├── .streamlit/
│   └── config.toml         # Streamlit configuration
├── requirements.txt
└── README.md
```

## Data Enrichment

The tool enriches the following Brandwatch columns:

### All Content
- Date
- Author
- Subreddit
- Reddit Score
- Full Text

### Posts
- Title
- Reddit Score Upvote Ratio
- Reddit Comments (count)
- Subreddit Subscribers
- Thread Author
- Thread Created Date
- Thread Id
- Thread URL

### Comments
- All post fields (for parent post)
- Comment body in Full Text
- Comment score

### Metadata Columns
- `_Enrichment_Status`: success/deleted/private/error
- `_Enrichment_Error`: Error message if failed
- `_Enrichment_Timestamp`: Processing timestamp
- `_Reddit_Post_Type`: self/link/crosspost
- `_Is_Comment`: true/false
- `_Cache_Hit`: true/false

## Caching

The tool uses SQLite-based caching to optimize performance:

- **Location**: `~/.reddit_enricher/cache.db`
- **TTL**: 24 hours (default)
- **What's cached**: Posts, comments, subreddits, author data
- **Cache hit rate**: Typically 40-70% on similar exports
- **Benefits**: 10x faster on subsequent runs

## Error Handling

The tool handles various error scenarios:

| Error Type | Description | Status Code |
|------------|-------------|-------------|
| `DELETED_POST` | Post was deleted | ❌ Deleted |
| `DELETED_COMMENT` | Comment was deleted | ❌ Deleted |
| `PRIVATE_SUBREDDIT` | Subreddit is private | 🔒 Private |
| `BANNED_SUBREDDIT` | Subreddit is banned | 🚫 Banned |
| `INVALID_URL` | URL not parseable | ⚠️ Invalid |
| `ERROR` | API or network error | ⚠️ Error |

All errors are logged and included in the downloadable error report.

## Rate Limits

The tool respects Reddit's API rate limits:

- **Limit**: 60 requests per minute (OAuth authenticated)
- **Strategy**: Automatic throttling with rate limiter
- **Optimization**: Batch fetching (100 posts per request)
- **Result**: 99% reduction in API calls

## Troubleshooting

### Connection Issues

**Problem**: "Connection failed" when testing credentials

**Solutions**:
- Verify Client ID and Secret are correct
- Ensure app type is "script" (not "web app")
- Check internet connection
- Try regenerating credentials

### Processing Issues

**Problem**: High number of errors or deleted content

**Explanation**: Normal for older Reddit data (posts get deleted over time)

**Action**: Review error report to understand failures

### Performance Issues

**Problem**: Processing is slow

**Solutions**:
- Enable caching
- Disable author karma fetching
- Process during off-peak hours

## Data Directory

Application data is stored in `~/.reddit_enricher/`:

- `cache.db` - Cached Reddit data
- `credentials.enc` - Encrypted credentials
- `key.key` - Encryption key
- `logs/` - Application logs

## Security

- Credentials are encrypted using Fernet (symmetric encryption)
- Encryption key stored locally
- No credentials are logged
- HTTPS used for all API requests

## Dependencies

- `streamlit>=1.30.0` - Web interface
- `praw>=7.7.0` - Reddit API wrapper
- `pandas>=2.0.0` - Data manipulation
- `openpyxl>=3.1.0` - Excel file handling
- `cryptography>=41.0.0` - Credential encryption
- `python-dotenv>=1.0.0` - Environment configuration

## License

This project is licensed under the MIT License.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

For issues or questions:
1. Check the **Help** page in the application
2. Review the logs in `~/.reddit_enricher/logs/`
3. Open an issue on GitHub

## Acknowledgments

- Built with [Streamlit](https://streamlit.io/)
- Uses [PRAW](https://praw.readthedocs.io/) for Reddit API access
- Designed for Brandwatch export enrichment

---

**Note**: This tool uses Reddit's official API and respects all rate limits. It's designed for legitimate data enrichment purposes and follows Reddit's API terms of service.
