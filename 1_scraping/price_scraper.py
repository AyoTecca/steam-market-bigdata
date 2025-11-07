"""
Price Scraper - Phase 2
Gets current prices for all collected items
Time: 4-6 hours (or 1.5-2 hours per person if distributed)
"""

import requests
import pandas as pd
import time
import random
import logging
from datetime import datetime
from tqdm import tqdm
from pathlib import Path
import sys
import uuid

sys.path.append(str(Path(__file__).parent.parent))

try:
    from config import *
except ImportError:
    print("⚠️  Run from project root")
    sys.exit(1)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOGS_DIR / 'price_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class PriceScraper:
    """Scrapes current prices for items"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.total_prices = 0
        self.failed_items = []
        
    def get_price(self, appid, market_hash_name, currency='USD'):
        """
        Get current price for a single item
        
        Args:
            appid: Game app ID
            market_hash_name: Item identifier
            currency: Currency code
        
        Returns:
            Dict with price data or None
        """
        params = {
            'appid': appid,
            'market_hash_name': market_hash_name,
            'currency': CURRENCIES.get(currency, 1)
        }
        
        for attempt in range(MAX_RETRIES):
            try:
                response = self.session.get(
                    ENDPOINTS['price_overview'],
                    params=params,
                    timeout=TIMEOUT
                )
                
                if response.status_code == 429:
                    wait = 60 * (attempt + 1)
                    logger.warning(f"Rate limited. Waiting {wait}s...")
                    time.sleep(wait)
                    continue
                
                if response.status_code != 200:
                    return None
                
                data = response.json()
                
                if not data.get('success'):
                    return None
                
                # Parse prices (remove currency symbols)
                lowest = data.get('lowest_price', '0')
                median = data.get('median_price', '0')
                volume = data.get('volume', '0')
                
                # Clean price strings
                lowest_clean = self._parse_price(lowest)
                median_clean = self._parse_price(median)
                volume_clean = self._parse_volume(volume)
                
                return {
                    'price_id': str(uuid.uuid4()),
                    'market_hash_name': market_hash_name,
                    'app_id': appid,
                    'lowest_price': lowest_clean,
                    'lowest_price_text': lowest,
                    'median_price': median_clean,
                    'median_price_text': median,
                    'volume': volume_clean,
                    'volume_text': volume,
                    'currency': currency,
                    'timestamp': datetime.now().isoformat()
                }
                
            except Exception as e:
                logger.debug(f"Error getting price (attempt {attempt + 1}): {e}")
                if attempt == MAX_RETRIES - 1:
                    return None
                time.sleep(5)
        
        return None
    
    def _parse_price(self, price_str):
        """Parse price string to float"""
        if not price_str:
            return 0.0
        try:
            # Remove currency symbols and convert
            clean = price_str.replace('$', '').replace('€', '').replace('£', '')
            clean = clean.replace(',', '.').strip()
            return float(clean)
        except:
            return 0.0
    
    def _parse_volume(self, volume_str):
        """Parse volume string to int"""
        if not volume_str:
            return 0
        try:
            clean = volume_str.replace(',', '').strip()
            return int(clean)
        except:
            return 0
    
    def scrape_prices(self, items_df, start_idx=0, end_idx=None):
        """
        Scrape prices for a list of items
        
        Args:
            items_df: DataFrame with items
            start_idx: Starting index (for distribution)
            end_idx: Ending index (for distribution)
        """
        if end_idx is None:
            end_idx = len(items_df)
        
        items_subset = items_df.iloc[start_idx:end_idx]
        
        logger.info(f"\n{'='*70}")
        logger.info(f"💰 Scraping prices for items {start_idx} to {end_idx}")
        logger.info(f"   Total items: {len(items_subset):,}")
        logger.info(f"{'='*70}")
        
        prices = []
        batch_size = PRICES_PER_BATCH
        
        pbar = tqdm(
            items_subset.iterrows(),
            total=len(items_subset),
            desc="Fetching prices"
        )
        
        for idx, item in pbar:
            price_data = self.get_price(
                item['app_id'],
                item['market_hash_name'],
                DEFAULT_CURRENCY
            )
            
            if price_data:
                # Add item_id for joining
                price_data['item_id'] = item['item_id']
                prices.append(price_data)
                self.total_prices += 1
                
                pbar.set_postfix({
                    'prices': len(prices),
                    'failed': len(self.failed_items),
                    'last': f"${price_data['lowest_price']:.2f}"
                })
            else:
                self.failed_items.append(item['item_id'])
            
            # Rate limiting
            time.sleep(random.uniform(*PRICE_DELAY))
            
            # Save checkpoint every batch
            if len(prices) % batch_size == 0 and prices:
                self._save_checkpoint(prices, start_idx // 10000)
        
        pbar.close()
        
        logger.info(f"✅ Collected {len(prices):,} prices")
        logger.info(f"❌ Failed: {len(self.failed_items):,}")
        
        return pd.DataFrame(prices)
    
    def _save_checkpoint(self, prices, batch_num):
        """Save prices checkpoint"""
        df = pd.DataFrame(prices)
        path = RAW_DATA_DIR / "prices" / f"prices_checkpoint_{batch_num}.csv"
        df.to_csv(path, index=False)
        logger.debug(f"💾 Checkpoint: {len(prices)} prices")


def main():
    """Main execution"""
    print("=" * 70)
    print("💰 STEAM MARKET PRICE SCRAPER")
    print("=" * 70)
    
    # Load items
    items_path = RAW_DATA_DIR / "items" / "all_items.csv"
    if not items_path.exists():
        print(f"❌ Items file not found: {items_path}")
        print("   Run item_collector.py first!")
        return
    
    items_df = pd.read_csv(items_path)
    logger.info(f"📂 Loaded {len(items_df):,} items")
    
    # Filter items with listings
    items_df = items_df[items_df['sell_listings'] > 0]
    logger.info(f"📊 Items with listings: {len(items_df):,}")
    
    # Option to scrape subset
    print(f"\n📊 Total items to scrape: {len(items_df):,}")
    print(f"⏱️  Estimated time: {(len(items_df) * 1.5) / 3600:.1f} hours")
    print("\nOptions:")
    print("  1. All items (full dataset)")
    print("  2. Sample (10,000 items - for testing)")
    print("  3. Top items (items with most listings)")
    print("  4. Custom range (specify start/end indices)")
    
    choice = input("\n🎯 Your choice (1-4): ").strip()
    
    if choice == '1':
        items_to_scrape = items_df
    elif choice == '2':
        items_to_scrape = items_df.sample(n=min(10000, len(items_df)), random_state=42)
        logger.info(f"📊 Sampling {len(items_to_scrape):,} items")
    elif choice == '3':
        n = int(input("How many top items? (e.g., 5000): "))
        items_to_scrape = items_df.nlargest(n, 'sell_listings')
        logger.info(f"📊 Top {len(items_to_scrape):,} items by listings")
    elif choice == '4':
        start = int(input("Start index: "))
        end = int(input("End index: "))
        items_to_scrape = items_df.iloc[start:end]
        logger.info(f"📊 Custom range: {len(items_to_scrape):,} items")
    else:
        print("❌ Invalid choice")
        return
    
    # Confirm
    response = input(f"\n🚀 Scrape {len(items_to_scrape):,} items? (y/n): ")
    if response.lower() != 'y':
        print("❌ Cancelled")
        return
    
    # Start scraping
    scraper = PriceScraper()
    start_time = time.time()
    
    try:
        prices_df = scraper.scrape_prices(items_to_scrape)
        
        if not prices_df.empty:
            # Save prices
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = RAW_DATA_DIR / "prices" / f"prices_{timestamp}.csv"
            prices_df.to_csv(output_path, index=False)
            
            # Also save as latest
            latest_path = RAW_DATA_DIR / "prices" / "prices_latest.csv"
            prices_df.to_csv(latest_path, index=False)
            
            elapsed = time.time() - start_time
            
            print("\n" + "=" * 70)
            print("✅ PRICE SCRAPING COMPLETE!")
            print("=" * 70)
            print(f"📊 Prices collected: {len(prices_df):,}")
            print(f"📊 Success rate: {len(prices_df)/len(items_to_scrape)*100:.1f}%")
            print(f"⏱️  Time: {elapsed/3600:.2f} hours")
            print(f"📁 Saved to: {output_path}")
            
            # Statistics
            if 'lowest_price' in prices_df.columns:
                print(f"\n📈 Price Statistics:")
                print(f"   Average: ${prices_df['lowest_price'].mean():.2f}")
                print(f"   Median: ${prices_df['lowest_price'].median():.2f}")
                print(f"   Max: ${prices_df['lowest_price'].max():.2f}")
                print(f"   Total volume: {prices_df['volume'].sum():,}")
            
            print("\n🚀 Next: python 2_processing/data_merger.py")
            print("=" * 70)
        
    except KeyboardInterrupt:
        logger.warning("\n⚠️  Interrupted by user")
        logger.info(f"Prices collected: {scraper.total_prices:,}")


if __name__ == "__main__":
    main()