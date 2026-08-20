# app/config.py

BASE_URL = "https://books.toscrape.com"
CATALOGUE_URL_TEMPLATE = "https://books.toscrape.com/catalogue/page-{page_num}.html"

# Polite User-Agent identifying your application
HEADERS = {
    "User-Agent": "FlyRankPoliteScraper/1.0 (+http://yourproject.com/bot; bot@flyrank.com)"
}

REQUEST_TIMEOUT = 10        # Seconds before aborting a stalled request
POLITE_DELAY_SECONDS = 0.5   # Base throttle delay between requests
MAX_RETRIES = 3             # Number of retry attempts on failure
BACKOFF_FACTOR = 1.5        # Multiplier for exponential backoff