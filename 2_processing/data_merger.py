"""
Data Merger - Phase 3
Merges items + prices into final dataset
Time: 5-10 minutes
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from datetime import datetime
import glob
import sys

sys.path.append(str(Path(__file__).parent.parent))

try:
    from config import *
except ImportError:
    print("⚠️  Run from project root")
    sys.exit(1)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DataMerger:
    """Merges and processes market data"""
    
    def __init__(self):
        self.items_df = None
        self.prices_df = None
        self.final_df = None
    
    def load_items(self):
        """Load all items data"""
        logger.info("📥 Loading items...")
        
        items_path = RAW_DATA_DIR / "items" / "all_items.csv"
        if not items_path.exists():
            logger.error(f"❌ Items file not found: {items_path}")
            return None
        
        self.items_df = pd.read_csv(items_path)
        logger.info(f"✅ Loaded {len(self.items_df):,} items")
        
        return self.items_df
    
    def load_prices(self):
        """Load all price data (including from multiple workers)"""
        logger.info("📥 Loading prices...")
        
        price_files = glob.glob(str(RAW_DATA_DIR / "prices" / "prices_*.csv"))
        
        # Filter out checkpoints
        price_files = [f for f in price_files if 'checkpoint' not in f]
        
        if not price_files:
            logger.error("❌ No price files found!")
            return None
        
        logger.info(f"   Found {len(price_files)} price file(s)")
        
        dfs = []
        for file in price_files:
            try:
                df = pd.read_csv(file)
                dfs.append(df)
                logger.info(f"   ✓ {Path(file).name}: {len(df):,} prices")
            except Exception as e:
                logger.error(f"   ✗ Error loading {file}: {e}")
        
        if not dfs:
            logger.error("❌ No price data loaded!")
            return None
        
        # Concatenate all price data
        self.prices_df = pd.concat(dfs, ignore_index=True)
        
        # Remove duplicates (in case of overlapping workers)
        initial_count = len(self.prices_df)
        self.prices_df = self.prices_df.drop_duplicates(subset=['market_hash_name', 'app_id'])
        duplicates = initial_count - len(self.prices_df)
        
        if duplicates > 0:
            logger.info(f"   Removed {duplicates:,} duplicate prices")
        
        logger.info(f"✅ Loaded {len(self.prices_df):,} unique prices")
        
        return self.prices_df
    
    def merge_data(self):
        """Merge items and prices"""
        logger.info("\n🔗 Merging items with prices...")
        
        if self.items_df is None or self.prices_df is None:
            logger.error("❌ Data not loaded!")
            return None
        
        # Merge on market_hash_name and app_id
        self.final_df = self.items_df.merge(
            self.prices_df,
            on=['market_hash_name', 'app_id'],
            how='left',
            suffixes=('_item', '_price')
        )
        
        logger.info(f"✅ Merged dataset: {len(self.final_df):,} rows")
        
        # Report coverage
        has_price = self.final_df['lowest_price'].notna().sum()
        coverage = (has_price / len(self.final_df)) * 100
        logger.info(f"📊 Price coverage: {has_price:,} / {len(self.final_df):,} ({coverage:.1f}%)")
        
        return self.final_df
    
    def clean_data(self):
        """Clean and validate merged data"""
        logger.info("\n🧹 Cleaning data...")
        
        initial_count = len(self.final_df)
        
        # Remove duplicates
        self.final_df = self.final_df.drop_duplicates(subset=['item_id'])
        
        # Convert timestamps
        if 'timestamp_collected' in self.final_df.columns:
            self.final_df['timestamp_collected'] = pd.to_datetime(
                self.final_df['timestamp_collected'],
                errors='coerce'
            )
        
        if 'timestamp' in self.final_df.columns:
            self.final_df['timestamp_price'] = pd.to_datetime(
                self.final_df['timestamp'],
                errors='coerce'
            )
        
        # Fill missing numeric values
        numeric_cols = ['lowest_price', 'median_price', 'volume', 'sell_listings', 'sell_price']
        for col in numeric_cols:
            if col in self.final_df.columns:
                self.final_df[col] = pd.to_numeric(self.final_df[col], errors='coerce').fillna(0)
        
        logger.info(f"✅ Cleaned dataset: {len(self.final_df):,} rows")
        
        return self.final_df
    
    def add_features(self):
        """Add derived features"""
        logger.info("\n⚡ Engineering features...")
        
        # Price categories
        self.final_df['price_category'] = pd.cut(
            self.final_df['lowest_price'],
            bins=[0, 0.1, 1, 5, 50, 500, 5000, float('inf')],
            labels=['micro', 'budget', 'low', 'medium', 'high', 'premium', 'luxury']
        )
        
        # Volume categories
        self.final_df['volume_category'] = pd.cut(
            self.final_df['volume'],
            bins=[0, 10, 100, 1000, 10000, float('inf')],
            labels=['very_low', 'low', 'medium', 'high', 'very_high']
        )
        
        # Listings categories
        self.final_df['listings_category'] = pd.cut(
            self.final_df['sell_listings'],
            bins=[0, 10, 100, 1000, 10000, float('inf')],
            labels=['rare', 'uncommon', 'common', 'abundant', 'oversupplied']
        )
        
        # Calculate price per listing (liquidity indicator)
        self.final_df['price_per_listing'] = (
            self.final_df['lowest_price'] / (self.final_df['sell_listings'] + 1)
        )
        
        # Price-volume ratio
        self.final_df['price_volume_ratio'] = (
            self.final_df['lowest_price'] / (self.final_df['volume'] + 1)
        )
        
        # Has price flag
        self.final_df['has_price_data'] = self.final_df['lowest_price'] > 0
        
        logger.info("✅ Features added")
        
        return self.final_df
    
    def generate_summary(self):
        """Generate summary statistics"""
        logger.info("\n" + "=" * 70)
        logger.info("📊 DATASET SUMMARY")
        logger.info("=" * 70)
        
        print(f"\n📈 Basic Info:")
        print(f"   Total rows: {len(self.final_df):,}")
        print(f"   Unique items: {self.final_df['item_id'].nunique():,}")
        print(f"   Games: {self.final_df['game_name'].nunique()}")
        print(f"   Items with prices: {self.final_df['has_price_data'].sum():,}")
        
        print(f"\n💰 Price Statistics:")
        priced_items = self.final_df[self.final_df['lowest_price'] > 0]
        if not priced_items.empty:
            print(f"   Average: ${priced_items['lowest_price'].mean():.2f}")
            print(f"   Median: ${priced_items['lowest_price'].median():.2f}")
            print(f"   Min: ${priced_items['lowest_price'].min():.2f}")
            print(f"   Max: ${priced_items['lowest_price'].max():.2f}")
        
        print(f"\n📊 Volume Statistics:")
        print(f"   Total volume: {self.final_df['volume'].sum():,}")
        print(f"   Average volume: {self.final_df['volume'].mean():.0f}")
        print(f"   Total listings: {self.final_df['sell_listings'].sum():,}")
        
        print(f"\n🎮 By Game:")
        game_stats = self.final_df.groupby('game_name').agg({
            'item_id': 'count',
            'lowest_price': 'mean',
            'volume': 'sum'
        }).round(2)
        print(game_stats.to_string())
        
        print(f"\n💎 Top 10 Most Expensive Items:")
        top_expensive = self.final_df.nlargest(10, 'lowest_price')[
            ['market_name', 'game_name', 'lowest_price', 'volume']
        ]
        print(top_expensive.to_string(index=False))
        
        print(f"\n🔥 Top 10 Most Traded Items:")
        top_volume = self.final_df.nlargest(10, 'volume')[
            ['market_name', 'game_name', 'lowest_price', 'volume']
        ]
        print(top_volume.to_string(index=False))
        
        logger.info("=" * 70)
    
    def save_data(self):
        """Save processed data"""
        logger.info("\n💾 Saving processed data...")
        
        # Save as CSV
        csv_path = PROCESSED_DATA_DIR / "market_data_full.csv"
        self.final_df.to_csv(csv_path, index=False)
        logger.info(f"   ✓ CSV: {csv_path}")
        logger.info(f"     Size: {csv_path.stat().st_size / 1024**2:.1f} MB")
        
        # Save as Parquet (compressed)
        parquet_path = PROCESSED_DATA_DIR / "market_data_full.parquet"
        self.final_df.to_parquet(parquet_path, index=False, compression='snappy')
        logger.info(f"   ✓ Parquet: {parquet_path}")
        logger.info(f"     Size: {parquet_path.stat().st_size / 1024**2:.1f} MB")
        
        # Save summary
        summary_path = PROCESSED_DATA_DIR / "summary_stats.txt"
        with open(summary_path, 'w') as f:
            f.write("STEAM MARKET DATASET SUMMARY\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 70 + "\n\n")
            f.write(f"Total Items: {len(self.final_df):,}\n")
            f.write(f"Games: {self.final_df['game_name'].nunique()}\n")
            f.write(f"Items with Prices: {self.final_df['has_price_data'].sum():,}\n")
            f.write(f"Total Market Volume: {self.final_df['volume'].sum():,}\n")
        
        logger.info(f"   ✓ Summary: {summary_path}")
        logger.info(f"\n✅ All data saved to {PROCESSED_DATA_DIR}")


def main():
    """Main execution"""
    print("=" * 70)
    print("🔧 STEAM MARKET DATA MERGER")
    print("=" * 70)
    
    merger = DataMerger()
    
    # Step 1: Load data
    print("\n📌 Step 1: Loading data...")
    items = merger.load_items()
    prices = merger.load_prices()
    
    if items is None or prices is None:
        print("❌ Failed to load data!")
        return
    
    # Step 2: Merge
    print("\n📌 Step 2: Merging data...")
    merged = merger.merge_data()
    
    if merged is None:
        return
    
    # Step 3: Clean
    print("\n📌 Step 3: Cleaning data...")
    merger.clean_data()
    
    # Step 4: Add features
    print("\n📌 Step 4: Engineering features...")
    merger.add_features()
    
    # Step 5: Summary
    print("\n📌 Step 5: Generating summary...")
    merger.generate_summary()
    
    # Step 6: Save
    print("\n📌 Step 6: Saving data...")
    merger.save_data()
    
    # Final message
    print("\n" + "=" * 70)
    print("✅ DATA PROCESSING COMPLETE!")
    print("=" * 70)
    print(f"📊 Final dataset: {len(merger.final_df):,} rows")
    print(f"📁 Location: {PROCESSED_DATA_DIR}/")
    print("\n🚀 Next: python 3_analysis/exploratory_analysis.py")
    print("=" * 70)


if __name__ == "__main__":
    main()