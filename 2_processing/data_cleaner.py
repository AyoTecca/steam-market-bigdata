"""
Data Cleaner
Advanced cleaning and validation beyond basic merger
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import sys

sys.path.append(str(Path(__file__).parent.parent))

try:
    from config import *
except ImportError:
    print("⚠️  Run from project root")
    sys.exit(1)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataCleaner:
    """Advanced data cleaning"""
    
    def __init__(self, df):
        self.df = df.copy()
        self.initial_count = len(df)
        
    def remove_outliers(self, column='lowest_price', method='iqr', threshold=3):
        """Remove price outliers"""
        logger.info(f"\n🧹 Removing outliers from {column}...")
        
        if column not in self.df.columns:
            return self.df
        
        initial = len(self.df)
        
        if method == 'iqr':
            Q1 = self.df[column].quantile(0.25)
            Q3 = self.df[column].quantile(0.75)
            IQR = Q3 - Q1
            lower = Q1 - 1.5 * IQR
            upper = Q3 + 1.5 * IQR
            self.df = self.df[(self.df[column] >= lower) & (self.df[column] <= upper)]
        
        elif method == 'zscore':
            z_scores = np.abs((self.df[column] - self.df[column].mean()) / self.df[column].std())
            self.df = self.df[z_scores < threshold]
        
        removed = initial - len(self.df)
        logger.info(f"   Removed {removed:,} outliers ({removed/initial*100:.1f}%)")
        
        return self.df
    
    def fix_price_formats(self):
        """Clean price text fields"""
        logger.info("\n💰 Fixing price formats...")
        
        price_cols = [col for col in self.df.columns if 'price' in col.lower() and 'text' in col.lower()]
        
        for col in price_cols:
            if col in self.df.columns:
                # Remove currency symbols
                self.df[col] = self.df[col].astype(str).str.replace('$', '').str.replace('€', '')
                self.df[col] = self.df[col].str.replace('£', '').str.replace(',', '.')
        
        logger.info(f"   Cleaned {len(price_cols)} price text columns")
        
        return self.df
    
    def validate_data_quality(self):
        """Check data quality"""
        logger.info("\n✅ Validating data quality...")
        
        issues = []
        
        # Check for negative prices
        if 'lowest_price' in self.df.columns:
            neg_prices = (self.df['lowest_price'] < 0).sum()
            if neg_prices > 0:
                issues.append(f"Negative prices: {neg_prices}")
                self.df = self.df[self.df['lowest_price'] >= 0]
        
        # Check for missing critical fields
        critical_fields = ['item_id', 'market_hash_name', 'app_id']
        for field in critical_fields:
            if field in self.df.columns:
                missing = self.df[field].isna().sum()
                if missing > 0:
                    issues.append(f"Missing {field}: {missing}")
        
        # Check for duplicates
        if 'item_id' in self.df.columns:
            dups = self.df['item_id'].duplicated().sum()
            if dups > 0:
                issues.append(f"Duplicate item_ids: {dups}")
                self.df = self.df.drop_duplicates(subset=['item_id'])
        
        if issues:
            logger.warning(f"   Found issues: {', '.join(issues)}")
        else:
            logger.info("   ✅ No major issues found")
        
        return self.df
    
    def standardize_text(self):
        """Standardize text fields"""
        logger.info("\n📝 Standardizing text fields...")
        
        text_cols = ['game_name', 'market_name', 'rarity', 'quality']
        
        for col in text_cols:
            if col in self.df.columns:
                # Strip whitespace
                self.df[col] = self.df[col].astype(str).str.strip()
                # Remove extra spaces
                self.df[col] = self.df[col].str.replace(r'\s+', ' ', regex=True)
        
        logger.info("   ✅ Text standardized")
        
        return self.df
    
    def handle_missing_values(self):
        """Handle missing values intelligently"""
        logger.info("\n❓ Handling missing values...")
        
        # Numeric columns: fill with 0
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            missing = self.df[col].isna().sum()
            if missing > 0:
                self.df[col] = self.df[col].fillna(0)
                logger.info(f"   {col}: filled {missing} with 0")
        
        # Categorical columns: fill with 'Unknown'
        cat_cols = self.df.select_dtypes(include=['object']).columns
        for col in cat_cols:
            missing = self.df[col].isna().sum()
            if missing > 0:
                self.df[col] = self.df[col].fillna('Unknown')
                logger.info(f"   {col}: filled {missing} with 'Unknown'")
        
        return self.df
    
    def get_cleaned_data(self):
        """Return cleaned DataFrame"""
        return self.df
    
    def summary(self):
        """Print cleaning summary"""
        final_count = len(self.df)
        removed = self.initial_count - final_count
        
        print("\n" + "=" * 70)
        print("📊 CLEANING SUMMARY")
        print("=" * 70)
        print(f"   Initial rows: {self.initial_count:,}")
        print(f"   Final rows: {final_count:,}")
        print(f"   Removed: {removed:,} ({removed/self.initial_count*100:.1f}%)")
        print(f"   Data quality: {'✅ Good' if removed/self.initial_count < 0.05 else '⚠️  Check issues'}")
        print("=" * 70)


def main():
    """Main execution"""
    print("=" * 70)
    print("🧹 DATA CLEANER")
    print("=" * 70)
    
    # Load processed data
    input_path = PROCESSED_DATA_DIR / "market_data_full.csv"
    if not input_path.exists():
        print(f"❌ File not found: {input_path}")
        print("   Run data_merger.py first!")
        return
    
    df = pd.read_csv(input_path)
    logger.info(f"📂 Loaded {len(df):,} rows")
    
    # Clean
    cleaner = DataCleaner(df)
    
    # Run cleaning steps
    cleaner.validate_data_quality()
    cleaner.fix_price_formats()
    cleaner.standardize_text()
    cleaner.handle_missing_values()
    cleaner.remove_outliers(column='lowest_price', method='iqr')
    
    # Get cleaned data
    cleaned_df = cleaner.get_cleaned_data()
    
    # Save
    output_path = PROCESSED_DATA_DIR / "market_data_cleaned.csv"
    cleaned_df.to_csv(output_path, index=False)
    
    output_parquet = PROCESSED_DATA_DIR / "market_data_cleaned.parquet"
    cleaned_df.to_parquet(output_parquet, index=False)
    
    # Summary
    cleaner.summary()
    
    print(f"\n💾 Saved cleaned data to:")
    print(f"   {output_path}")
    print(f"   {output_parquet}")
    print("=" * 70)


if __name__ == "__main__":
    main()