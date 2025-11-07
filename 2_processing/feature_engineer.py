"""
Feature Engineer
Creates advanced features for ML models
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import sys
from datetime import datetime

sys.path.append(str(Path(__file__).parent.parent))

try:
    from config import *
except ImportError:
    print("⚠️  Run from project root")
    sys.exit(1)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FeatureEngineer:
    """Create ML-ready features"""
    
    def __init__(self, df):
        self.df = df.copy()
        self.new_features = []
        
    def create_price_features(self):
        """Price-related features"""
        logger.info("\n💰 Creating price features...")
        
        if 'lowest_price' in self.df.columns and 'median_price' in self.df.columns:
            # Price spread
            self.df['price_spread'] = self.df['median_price'] - self.df['lowest_price']
            self.df['price_spread_pct'] = (self.df['price_spread'] / (self.df['lowest_price'] + 0.01)) * 100
            self.new_features.extend(['price_spread', 'price_spread_pct'])
            
        # Log transform (for ML)
        if 'lowest_price' in self.df.columns:
            self.df['log_price'] = np.log1p(self.df['lowest_price'])
            self.new_features.append('log_price')
        
        # Price per volume
        if 'lowest_price' in self.df.columns and 'volume' in self.df.columns:
            self.df['price_per_volume'] = self.df['lowest_price'] / (self.df['volume'] + 1)
            self.new_features.append('price_per_volume')
        
        logger.info(f"   Created {len([f for f in self.new_features if 'price' in f])} price features")
        
        return self.df
    
    def create_liquidity_features(self):
        """Market liquidity indicators"""
        logger.info("\n💧 Creating liquidity features...")
        
        if 'volume' in self.df.columns and 'sell_listings' in self.df.columns:
            # Volume to listings ratio
            self.df['volume_per_listing'] = self.df['volume'] / (self.df['sell_listings'] + 1)
            self.df['listings_per_volume'] = self.df['sell_listings'] / (self.df['volume'] + 1)
            
            # Liquidity score
            self.df['liquidity_score'] = np.log1p(self.df['volume']) / np.log1p(self.df['sell_listings'] + 1)
            
            self.new_features.extend(['volume_per_listing', 'listings_per_volume', 'liquidity_score'])
        
        # Market depth categories
        if 'sell_listings' in self.df.columns:
            self.df['market_depth'] = pd.cut(
                self.df['sell_listings'],
                bins=[0, 10, 100, 1000, float('inf')],
                labels=['thin', 'moderate', 'deep', 'very_deep']
            )
            self.new_features.append('market_depth')
        
        logger.info(f"   Created {len([f for f in self.new_features if 'liquid' in f or 'volume' in f])} liquidity features")
        
        return self.df
    
    def create_popularity_features(self):
        """Item popularity metrics"""
        logger.info("\n⭐ Creating popularity features...")
        
        # Popularity score (composite)
        if all(col in self.df.columns for col in ['volume', 'sell_listings', 'lowest_price']):
            self.df['popularity_score'] = (
                np.log1p(self.df['volume']) * 0.5 +
                np.log1p(self.df['sell_listings']) * 0.3 +
                (1 / (np.log1p(self.df['lowest_price']) + 1)) * 0.2
            )
            self.new_features.append('popularity_score')
        
        # Trading intensity
        if 'volume' in self.df.columns:
            self.df['trading_intensity'] = pd.qcut(
                self.df['volume'],
                q=5,
                labels=['very_low', 'low', 'medium', 'high', 'very_high'],
                duplicates='drop'
            )
            self.new_features.append('trading_intensity')
        
        logger.info("   Created popularity features")
        
        return self.df
    
    def create_game_features(self):
        """Game-specific features"""
        logger.info("\n🎮 Creating game features...")
        
        if 'game_name' in self.df.columns:
            # Game market size
            game_item_counts = self.df.groupby('game_name').size()
            self.df['game_market_size'] = self.df['game_name'].map(game_item_counts)
            
            # Game average price
            game_avg_price = self.df.groupby('game_name')['lowest_price'].mean()
            self.df['game_avg_price'] = self.df['game_name'].map(game_avg_price)
            
            # Relative price (item price vs game average)
            self.df['relative_price'] = self.df['lowest_price'] / (self.df['game_avg_price'] + 0.01)
            
            self.new_features.extend(['game_market_size', 'game_avg_price', 'relative_price'])
        
        logger.info("   Created game features")
        
        return self.df
    
    def create_rarity_features(self):
        """Rarity-based features (CS:GO specific)"""
        logger.info("\n💎 Creating rarity features...")
        
        if 'rarity' in self.df.columns:
            # Rarity score (if we know the order)
            rarity_map = {
                'Consumer Grade': 1,
                'Industrial Grade': 2,
                'Mil-Spec Grade': 3,
                'Restricted': 4,
                'Classified': 5,
                'Covert': 6,
                'Extraordinary': 7,
                'Contraband': 8
            }
            
            self.df['rarity_score'] = self.df['rarity'].map(rarity_map).fillna(0)
            self.new_features.append('rarity_score')
        
        logger.info("   Created rarity features")
        
        return self.df
    
    def create_investment_features(self):
        """Investment potential indicators"""
        logger.info("\n📈 Creating investment features...")
        
        # High volume + low supply = good investment
        if all(col in self.df.columns for col in ['volume', 'sell_listings', 'lowest_price']):
            self.df['investment_score'] = (
                (self.df['volume'] / (self.df['sell_listings'] + 1)) *
                np.log1p(self.df['volume']) /
                (np.log1p(self.df['lowest_price']) + 1)
            )
            self.new_features.append('investment_score')
        
        # Value category
        if 'lowest_price' in self.df.columns:
            self.df['value_tier'] = pd.cut(
                self.df['lowest_price'],
                bins=[0, 1, 10, 50, 500, float('inf')],
                labels=['micro', 'low', 'mid', 'high', 'premium']
            )
            self.new_features.append('value_tier')
        
        logger.info("   Created investment features")
        
        return self.df
    
    def create_all_features(self):
        """Create all feature sets"""
        self.create_price_features()
        self.create_liquidity_features()
        self.create_popularity_features()
        self.create_game_features()
        self.create_rarity_features()
        self.create_investment_features()
        
        return self.df
    
    def summary(self):
        """Print feature engineering summary"""
        print("\n" + "=" * 70)
        print("⚡ FEATURE ENGINEERING SUMMARY")
        print("=" * 70)
        print(f"   Original features: {len(self.df.columns) - len(self.new_features)}")
        print(f"   New features created: {len(self.new_features)}")
        print(f"   Total features: {len(self.df.columns)}")
        print(f"\n   New features:")
        for i, feature in enumerate(self.new_features, 1):
            print(f"      {i:2d}. {feature}")
        print("=" * 70)


def main():
    """Main execution"""
    print("=" * 70)
    print("⚡ FEATURE ENGINEER")
    print("=" * 70)
    
    # Load data
    input_path = PROCESSED_DATA_DIR / "market_data_full.csv"
    if not input_path.exists():
        print(f"❌ File not found: {input_path}")
        return
    
    df = pd.read_csv(input_path)
    logger.info(f"📂 Loaded {len(df):,} rows with {len(df.columns)} features")
    
    # Engineer features
    engineer = FeatureEngineer(df)
    engineered_df = engineer.create_all_features()
    
    # Save
    output_path = PROCESSED_DATA_DIR / "market_data_with_features.csv"
    engineered_df.to_csv(output_path, index=False)
    
    output_parquet = PROCESSED_DATA_DIR / "market_data_with_features.parquet"
    engineered_df.to_parquet(output_parquet, index=False)
    
    # Summary
    engineer.summary()
    
    print(f"\n💾 Saved to:")
    print(f"   {output_path}")
    print(f"   {output_parquet}")
    print("\n🚀 Ready for ML models!")
    print("=" * 70)


if __name__ == "__main__":
    main()