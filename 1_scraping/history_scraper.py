"""
Historical Price Scraper - OPTIONAL
Collects historical price data for time-series analysis
This adds the 1M+ rows for your dataset if needed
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
import json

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
        logging.FileHandler(LOGS_DIR / 'history_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class HistoryScraper:
    """Scrapes historical price data for items"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.total_history_points = 0
        
    def get_price_history(self, appid, market_hash_name):
        """
        Get historical prices for an item
        
        Args:
            appid: Game app ID
            market_hash_name: Item identifier
            
        Returns:
            List of price points [{date, price, volume}, ...]
        """
        url = "https://steamcommunity.com/market/pricehistory/"
        
        params = {
            'appid': appid,
            'market_hash_name': market_hash_name
        }
        
        try:
            response = self.session.get(
                url,
                params=params,
                timeout=TIMEOUT
            )
            
            if response.status_code == 429:
                logger.warning("Rate limited on history API")
                time.sleep(60)
                return []
            
            if response.status_code != 200:
                return []
            
            data = response.json()
            
            if not data.get('success'):
                return []
            
            # Parse price history
            # Format: [["Nov 01 2024 01: +0", 12.34, "567"], ...]
            price_history = data.get('prices', [])
            
            parsed_history = []
            for entry in price_history:
                try:
                    date_str = entry[0]
                    price = float(entry[1])
                    volume = int(entry[2])
                    
                    # Parse date (format: "Nov 01 2024 01: +0")
                    # We'll just take the date part
                    date_part = ' '.join(date_str.split()[:3])
                    
                    parsed_history.append({
                        'date': date_part,
                        'date_raw': date_str,
                        'price': price,
                        'volume': volume,
                        'market_hash_name': market_hash_name,
                        'app_id': appid
                    })
                    
                except Exception as e:
                    logger.debug(f"Error parsing history entry: {e}")
                    continue
            
            return parsed_history
            
        except Exception as e:
            logger.debug(f"Error getting history for {market_hash_name}: {e}")
            return []
    
    def scrape_history_for_items(self, items_df, max_items=1000):
        """
        Scrape historical data for multiple items
        
        Args:
            items_df: DataFrame with items
            max_items: Maximum items to get history for
        """
        logger.info(f"\n{'='*70}")
        logger.info(f"📈 Scraping price history for up to {max_items} items")
        logger.info(f"{'='*70}")
        
        # Filter to items with high volume (more interesting history)
        if 'volume' in items_df.columns:
            items_df = items_df[items_df['volume'] > 10].copy()
        
        # Sort by volume descending (most traded items first)
        if 'volume' in items_df.columns:
            items_df = items_df.sort_values('volume', ascending=False)
        
        items_subset = items_df.head(max_items)
        
        all_history = []
        batch_size = 100
        
        pbar = tqdm(
            items_subset.iterrows(),
            total=len(items_subset),
            desc="Fetching price history"
        )
        
        for idx, item in pbar:
            history = self.get_price_history(
                item['app_id'],
                item['market_hash_name']
            )
            
            if history:
                # Add item metadata
                for point in history:
                    point['item_id'] = item.get('item_id', '')
                    point['game_name'] = item.get('game_name', '')
                
                all_history.extend(history)
                self.total_history_points += len(history)
                
                pbar.set_postfix({
                    'points': self.total_history_points,
                    'this_item': len(history)
                })
            
            # Rate limiting (history API is more strict)
            time.sleep(random.uniform(2.0, 4.0))
            
            # Save checkpoint every batch
            if (idx + 1) % batch_size == 0 and all_history:
                self._save_checkpoint(all_history, idx // batch_size)
        
        pbar.close()
        
        logger.info(f"✅ Collected {len(all_history):,} historical price points")
        
        return pd.DataFrame(all_history)
    
    def _save_checkpoint(self, history, batch_num):
        """Save history checkpoint"""
        df = pd.DataFrame(history)
        path = RAW_DATA_DIR / "history" / f"history_checkpoint_{batch_num}.csv"
        df.to_csv(path, index=False)
        logger.debug(f"💾 Checkpoint: {len(history)} history points")


def main():
    """Main execution"""
    print("=" * 70)
    print("📈 STEAM MARKET - HISTORICAL PRICE SCRAPER")
    print("=" * 70)
    print("\n⚠️  This is OPTIONAL and takes several hours")
    print("   Only run if you need time-series data")
    
    # Check if we have items and prices
    items_path = RAW_DATA_DIR / "items" / "all_items.csv"
    if not items_path.exists():
        print(f"\n❌ Items file not found: {items_path}")
        print("   Run item_collector.py first!")
        return
    
    # Load items
    items_df = pd.read_csv(items_path)
    logger.info(f"📂 Loaded {len(items_df):,} items")
    
    # Recommend top items only
    print(f"\n💡 Recommendation:")
    print(f"   Scrape history for top 500-1000 items (not all {len(items_df):,})")
    print(f"   Each item = ~100-300 price points = 50K-300K total points")
    print(f"   Time: ~2-4 hours for 1000 items")
    
    num_items = input(f"\n🎯 How many items to scrape history for? (default: 500): ").strip()
    num_items = int(num_items) if num_items else 500
    
    response = input(f"\n🚀 Scrape history for top {num_items} items? (y/n): ")
    if response.lower() != 'y':
        print("❌ Cancelled")
        return
    
    # Start scraping
    scraper = HistoryScraper()
    start_time = time.time()
    
    try:
        history_df = scraper.scrape_history_for_items(items_df, max_items=num_items)
        
        if not history_df.empty:
            # Save history
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = RAW_DATA_DIR / "history" / f"price_history_{timestamp}.csv"
            history_df.to_csv(output_path, index=False)
            
            elapsed = time.time() - start_time
            
            print("\n" + "=" * 70)
            print("✅ HISTORY SCRAPING COMPLETE!")
            print("=" * 70)
            print(f"📊 Price points collected: {len(history_df):,}")
            print(f"📊 Items with history: {history_df['item_id'].nunique():,}")
            print(f"⏱️  Time: {elapsed/3600:.2f} hours")
            print(f"📁 Saved to: {output_path}")
            
            # Statistics
            if 'date' in history_df.columns:
                print(f"\n📈 History Statistics:")
                print(f"   Date range: {history_df['date'].min()} to {history_df['date'].max()}")
                print(f"   Avg points per item: {len(history_df) / history_df['item_id'].nunique():.0f}")
            
            print("\n🎉 You now have time-series data for advanced analysis!")
            print("=" * 70)
    
    except KeyboardInterrupt:
        logger.warning("\n⚠️  Interrupted by user")


if __name__ == "__main__":
    main()