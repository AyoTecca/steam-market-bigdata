"""
Item Collector - Phase 1
Collects all items from Steam Market for specified games
Fast: ~30-45 minutes for all games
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
import os

# FIX FOR WINDOWS EMOJI ENCODING ERROR
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')
    os.environ['PYTHONIOENCODING'] = 'utf-8'

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

try:
    from config import *
except ImportError:
    print("⚠️  Run from project root or check config.py exists")
    sys.exit(1)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOGS_DIR / 'item_collector.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ItemCollector:
    """Collects all items from Steam Market"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.total_items = 0
        
    def search_items(self, appid, start=0, count=100):
        """
        Search Steam Market for items
        
        Args:
            appid: Game app ID
            start: Starting index
            count: Items per page (max 100)
        """
        params = {
            'query': '',
            'start': start,
            'count': count,
            'search_descriptions': 0,
            'sort_column': 'quantity',
            'sort_dir': 'desc',
            'appid': appid,
            'norender': 1
        }
        
        for attempt in range(MAX_RETRIES):
            try:
                response = self.session.get(
                    ENDPOINTS['search'],
                    params=params,
                    timeout=TIMEOUT
                )
                
                if response.status_code == 429:
                    wait = 30 * (attempt + 1)
                    logger.warning(f"Rate limited. Waiting {wait}s...")
                    time.sleep(wait)
                    continue
                
                response.raise_for_status()
                data = response.json()
                
                if not data.get('success'):
                    logger.warning(f"API unsuccessful: {data}")
                    return []
                
                return data.get('results', [])
                
            except Exception as e:
                logger.error(f"Error on attempt {attempt + 1}: {e}")
                if attempt == MAX_RETRIES - 1:
                    return []
                time.sleep(5)
        
        return []
    
    def collect_game_items(self, game_key, game_info):
        """
        Collect all items for a specific game
        
        Args:
            game_key: Key like 'csgo', 'dota2'
            game_info: Dict with appid, name, etc.
        """
        appid = game_info['appid']
        game_name = game_info['name']
        
        logger.info(f"\n{'='*70}")
        logger.info(f"🎮 Collecting: {game_name} (appid: {appid})")
        logger.info(f"{'='*70}")
        
        all_items = []
        start = 0
        batch_size = 100
        no_results_count = 0
        
        pbar = tqdm(desc=f"{game_name} items", unit=" items")
        
        while True:
            items = self.search_items(appid, start, batch_size)
            
            if not items:
                no_results_count += 1
                if no_results_count >= 3:
                    logger.info(f"No more items found after {start}")
                    break
                time.sleep(2)
                start += batch_size
                continue
            
            no_results_count = 0
            
            for item in items:
                try:
                    # Extract relevant data
                    item_data = {
                        'item_id': f"{appid}_{item.get('hash_name', '')}",
                        'app_id': appid,
                        'game_name': game_name,
                        'game_key': game_key,
                        'market_hash_name': item.get('hash_name', ''),
                        'market_name': item.get('name', ''),
                        'sell_listings': item.get('sell_listings', 0),
                        'sell_price': item.get('sell_price', 0),
                        'sell_price_text': item.get('sell_price_text', ''),
                        'app_icon': item.get('app_icon', ''),
                        'timestamp_collected': datetime.now().isoformat()
                    }
                    
                    # Try to extract rarity/type from asset description
                    asset_desc = item.get('asset_description', {})
                    if asset_desc:
                        item_data['type'] = asset_desc.get('type', '')
                        
                        # Extract rarity from tags
                        tags = asset_desc.get('tags', [])
                        for tag in tags:
                            if tag.get('category') == 'Rarity':
                                item_data['rarity'] = tag.get('localized_tag_name', '')
                            elif tag.get('category') == 'Type':
                                item_data['item_type'] = tag.get('localized_tag_name', '')
                            elif tag.get('category') == 'Quality':
                                item_data['quality'] = tag.get('localized_tag_name', '')
                    
                    all_items.append(item_data)
                    pbar.update(1)
                    
                except Exception as e:
                    logger.debug(f"Error parsing item: {e}")
                    continue
            
            start += batch_size
            self.total_items = len(all_items)
            
            # Rate limiting
            time.sleep(random.uniform(*REQUEST_DELAY))
            
            # Save checkpoint every 1000 items
            if len(all_items) % 1000 == 0:
                self._save_checkpoint(all_items, game_key)
            
            # Stop if we've exceeded expected count
            if len(all_items) >= game_info['expected_items'] * 1.5:
                logger.info(f"Reached safety limit at {len(all_items)} items")
                break
        
        pbar.close()
        
        logger.info(f"✅ Collected {len(all_items):,} items for {game_name}")
        
        return pd.DataFrame(all_items)
    
    def _save_checkpoint(self, items, game_key):
        """Save progress checkpoint"""
        df = pd.DataFrame(items)
        path = RAW_DATA_DIR / "items" / f"{game_key}_checkpoint.csv"
        df.to_csv(path, index=False)
        logger.debug(f"💾 Checkpoint: {len(items)} items")


def main():
    """Main execution"""
    print("=" * 70)
    print("📦 STEAM MARKET ITEM COLLECTOR")
    print("=" * 70)
    
    collector = ItemCollector()
    
    # Select games to scrape
    print("\n📌 Available games:")
    for key, game in sorted(GAMES.items(), key=lambda x: x[1]['priority']):
        print(f"   {key:.<10} {game['name']:.<30} (~{game['expected_items']:,} items)")
    
    print("\nOptions:")
    print("  • Enter game key (csgo, dota2, tf2, etc.)")
    print("  • Enter 'all' for all games")
    print("  • Enter 'top3' for CS:GO, Dota 2, TF2")
    
    choice = input("\n🎯 Your choice: ").lower().strip()
    
    if choice == 'all':
        games_to_scrape = sorted(GAMES.items(), key=lambda x: x[1]['priority'])
    elif choice == 'top3':
        games_to_scrape = [(k, v) for k, v in GAMES.items() if v['priority'] <= 3]
        games_to_scrape.sort(key=lambda x: x[1]['priority'])
    elif choice in GAMES:
        games_to_scrape = [(choice, GAMES[choice])]
    else:
        print("❌ Invalid choice!")
        return
    
    print(f"\n🚀 Will scrape {len(games_to_scrape)} game(s)")
    response = input("Continue? (y/n): ")
    if response.lower() != 'y':
        print("❌ Cancelled")
        return
    
    # Collect items for each game
    start_time = time.time()
    all_dataframes = []
    
    for game_key, game_info in games_to_scrape:
        try:
            df = collector.collect_game_items(game_key, game_info)
            
            if not df.empty:
                # Save individual game file
                output_path = RAW_DATA_DIR / "items" / f"{game_key}_items.csv"
                df.to_csv(output_path, index=False)
                logger.info(f"💾 Saved to {output_path}")
                
                all_dataframes.append(df)
            
        except KeyboardInterrupt:
            logger.warning("\n⚠️  Interrupted by user")
            break
        except Exception as e:
            logger.error(f"❌ Error collecting {game_key}: {e}")
            continue
    
    # Combine all items
    if all_dataframes:
        combined_df = pd.concat(all_dataframes, ignore_index=True)
        
        # Save combined file
        combined_path = RAW_DATA_DIR / "items" / "all_items.csv"
        combined_df.to_csv(combined_path, index=False)
        
        elapsed = time.time() - start_time
        
        print("\n" + "=" * 70)
        print("✅ COLLECTION COMPLETE!")
        print("=" * 70)
        print(f"📊 Total items: {len(combined_df):,}")
        print(f"📊 Games: {combined_df['game_name'].nunique()}")
        print(f"⏱️  Time: {elapsed/60:.1f} minutes")
        print(f"📁 Saved to: {combined_path}")
        print("\n🚀 Next: python 1_scraping/price_scraper.py")
        print("=" * 70)


if __name__ == "__main__":
    main()