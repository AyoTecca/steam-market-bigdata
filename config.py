"""
Steam Market Big Data Project - Configuration
Analyzing digital item economies
"""

from pathlib import Path

# ============================================================================
# PROJECT STRUCTURE
# ============================================================================

PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"
LOGS_DIR = PROJECT_ROOT / "logs"

# Create directories
for directory in [RAW_DATA_DIR, PROCESSED_DATA_DIR, NOTEBOOKS_DIR, LOGS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

(RAW_DATA_DIR / "items").mkdir(exist_ok=True)
(RAW_DATA_DIR / "prices").mkdir(exist_ok=True)
(RAW_DATA_DIR / "history").mkdir(exist_ok=True)

# ============================================================================
# SCRAPING CONFIGURATION
# ============================================================================

# Target data collection
TARGET_ITEMS = 50_000           # Total items across all games
TARGET_PRICE_POINTS = 1_000_000 # Historical price points
ITEMS_PER_BATCH = 1000
PRICES_PER_BATCH = 500

# Rate limiting (Market API is more lenient than reviews)
REQUEST_DELAY = (0.5, 1.5)  # Seconds between requests
PRICE_DELAY = (1.0, 2.0)    # Slower for price requests
MAX_RETRIES = 3
TIMEOUT = 10

# Headers
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
]

HEADERS = {
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept': 'application/json, text/plain, */*',
    'Connection': 'keep-alive',
    'User-Agent': USER_AGENTS[0]
}

# ============================================================================
# STEAM MARKET ENDPOINTS
# ============================================================================

BASE_URL = "https://steamcommunity.com/market"

ENDPOINTS = {
    # Search for items in a game
    'search': f'{BASE_URL}/search/render/',
    
    # Get price overview for single item
    'price_overview': f'{BASE_URL}/priceoverview/',
    
    # Get price history (time series)
    'price_history': f'{BASE_URL}/pricehistory/',
    
    # Item details page
    'item_page': f'{BASE_URL}/listings/{{appid}}/{{market_hash_name}}',
}

# ============================================================================
# GAMES CONFIGURATION
# ============================================================================

GAMES = {
    'csgo': {
        'appid': 730,
        'name': 'Counter-Strike 2',
        'categories': ['Weapon', 'Knife', 'Gloves', 'Sticker', 'Agent', 'Music Kit'],
        'expected_items': 20000,
        'priority': 1  # Scrape first
    },
    'dota2': {
        'appid': 570,
        'name': 'Dota 2',
        'categories': ['Hero', 'Courier', 'Ward', 'Immortal', 'Arcana'],
        'expected_items': 15000,
        'priority': 2
    },
    'tf2': {
        'appid': 440,
        'name': 'Team Fortress 2',
        'categories': ['Weapon', 'Hat', 'Misc', 'Taunt', 'Paint'],
        'expected_items': 10000,
        'priority': 3
    },
    'pubg': {
        'appid': 578080,
        'name': 'PUBG',
        'categories': ['Skin', 'Crate'],
        'expected_items': 5000,
        'priority': 4
    },
    'rust': {
        'appid': 252490,
        'name': 'Rust',
        'categories': ['Skin', 'Item'],
        'expected_items': 3000,
        'priority': 5
    }
}

# Currency codes (for price conversion)
CURRENCIES = {
    'USD': 1,
    'GBP': 2,
    'EUR': 3,
    'CHF': 4,
    'RUB': 5,
    'PLN': 6,
    'BRL': 7,
    'JPY': 8,
    'KRW': 9,
    'CAD': 20,
    'KZT': 37,  # Kazakhstan Tenge
}

DEFAULT_CURRENCY = 'USD'

# ============================================================================
# DATA SCHEMA
# ============================================================================

ITEM_SCHEMA = {
    'item_id': 'str',              # Unique ID we generate
    'app_id': 'int',               # Steam app ID
    'game_name': 'str',            # Game name
    'market_hash_name': 'str',     # Unique item identifier
    'market_name': 'str',          # Display name
    'item_type': 'str',            # Weapon, Knife, etc.
    'rarity': 'str',               # Consumer, Covert, etc.
    'quality': 'str',              # Normal, StatTrak, etc.
    'sell_listings': 'int',        # Number of active listings
    'timestamp_collected': 'str'   # When we collected this
}

PRICE_SCHEMA = {
    'price_id': 'str',             # Unique price record ID
    'item_id': 'str',              # Links to item
    'market_hash_name': 'str',     # Item identifier
    'app_id': 'int',               # Game
    'lowest_price': 'float',       # Lowest sell order
    'median_price': 'float',       # Median price
    'volume': 'int',               # Trading volume
    'currency': 'str',             # USD, EUR, etc.
    'timestamp': 'str'             # When price was recorded
}

HISTORY_SCHEMA = {
    'history_id': 'str',           # Unique history point ID
    'item_id': 'str',              # Links to item
    'date': 'str',                 # Date of price point
    'price': 'float',              # Price at that time
    'volume': 'int',               # Daily volume
    'currency': 'str'              # Currency code
}

# ============================================================================
# ANALYSIS CONFIGURATION
# ============================================================================

# Price categories for analysis
PRICE_RANGES = {
    'micro': (0, 0.1),           # $0-0.10
    'budget': (0.1, 1),          # $0.10-1
    'low': (1, 5),               # $1-5
    'medium': (5, 50),           # $5-50
    'high': (50, 500),           # $50-500
    'premium': (500, 5000),      # $500-5000
    'luxury': (5000, 100000),    # $5000+
}

# CS:GO specific rarity tiers (in order)
CSGO_RARITIES = [
    'Consumer Grade',
    'Industrial Grade',
    'Mil-Spec Grade',
    'Restricted',
    'Classified',
    'Covert',
    'Extraordinary',
    'Contraband'
]

# Feature engineering settings
FEATURE_CONFIG = {
    'price_moving_averages': [7, 30, 90],  # Days
    'volatility_windows': [7, 30],          # Days
    'volume_thresholds': [10, 100, 1000],   # Daily trades
}

print("✅ Steam Market Configuration loaded")
print(f"📁 Project root: {PROJECT_ROOT}")
print(f"🎯 Target: {TARGET_ITEMS:,} items, {TARGET_PRICE_POINTS:,} price points")
print(f"🎮 Games: {', '.join(g['name'] for g in GAMES.values())}")