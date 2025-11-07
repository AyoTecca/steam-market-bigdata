"""
Distributed Price Scraper - For 3-Person Team
Each person scrapes a different portion of items
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from price_scraper import PriceScraper
from config import *
import pandas as pd
import logging
import time
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def distribute_scraping(worker_id, total_workers=3):
    """
    Distribute scraping across multiple workers
    
    Args:
        worker_id: 1, 2, or 3
        total_workers: Total number of workers (default 3)
    """
    print("=" * 70)
    print(f"💰 DISTRIBUTED PRICE SCRAPER - Worker {worker_id}/{total_workers}")
    print("=" * 70)
    
    # Load items
    items_path = RAW_DATA_DIR / "items" / "all_items.csv"
    if not items_path.exists():
        print(f"❌ Items file not found: {items_path}")
        print("   One person needs to run item_collector.py first!")
        return
    
    items_df = pd.read_csv(items_path)
    items_df = items_df[items_df['sell_listings'] > 0]
    
    logger.info(f"📂 Loaded {len(items_df):,} items total")
    
    # Calculate worker's portion
    items_per_worker = len(items_df) // total_workers
    start_idx = (worker_id - 1) * items_per_worker
    
    if worker_id == total_workers:
        end_idx = len(items_df)  # Last worker gets remainder
    else:
        end_idx = start_idx + items_per_worker
    
    worker_items = items_df.iloc[start_idx:end_idx]
    
    print(f"\n👤 Worker {worker_id} Assignment:")
    print(f"   Total items in dataset: {len(items_df):,}")
    print(f"   Your portion: {len(worker_items):,} items")
    print(f"   Index range: {start_idx} to {end_idx}")
    print(f"   Estimated time: {(len(worker_items) * 1.5) / 3600:.1f} hours")
    
    if not worker_items.empty:
        print(f"   First item: {worker_items.iloc[0]['market_name']}")
        print(f"   Last item: {worker_items.iloc[-1]['market_name']}")
    
    response = input(f"\n🚀 Start scraping as Worker {worker_id}? (y/n): ")
    if response.lower() != 'y':
        print("❌ Cancelled")
        return
    
    # Start scraping
    scraper = PriceScraper()
    start_time = time.time()
    
    try:
        prices_df = scraper.scrape_prices(worker_items)
        
        if not prices_df.empty:
            # Save with worker ID
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = RAW_DATA_DIR / "prices" / f"prices_worker{worker_id}_{timestamp}.csv"
            prices_df.to_csv(output_path, index=False)
            
            elapsed = time.time() - start_time
            
            print("\n" + "=" * 70)
            print(f"✅ WORKER {worker_id} COMPLETE!")
            print("=" * 70)
            print(f"📊 Prices collected: {len(prices_df):,}")
            print(f"📊 Success rate: {len(prices_df)/len(worker_items)*100:.1f}%")
            print(f"⏱️  Time: {elapsed/3600:.2f} hours")
            print(f"📁 Saved to: {output_path}")
            print("\n📤 Next steps:")
            print("   1. Push your data to GitHub")
            print("   2. Wait for other workers to finish")
            print("   3. Run: python 2_processing/data_merger.py")
            print("=" * 70)
    
    except KeyboardInterrupt:
        logger.warning(f"\n⚠️  Worker {worker_id} interrupted")


def main():
    """Main execution"""
    if len(sys.argv) > 1:
        worker_id = int(sys.argv[1])
    else:
        print("\n👥 Team Distribution:")
        print("   • Person 1: Worker 1 (items 1 - 33%)")
        print("   • Person 2: Worker 2 (items 34% - 67%)")
        print("   • Person 3: Worker 3 (items 68% - 100%)")
        
        worker_id = int(input("\n🔢 Enter your worker ID (1, 2, or 3): "))
    
    if worker_id not in [1, 2, 3]:
        print("❌ Invalid worker ID! Must be 1, 2, or 3")
        return
    
    distribute_scraping(worker_id, total_workers=3)


if __name__ == "__main__":
    main()