"""
Exploratory Analysis - Quick Insights
Generates statistics and insights from the market data
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys
from collections import Counter

sys.path.append(str(Path(__file__).parent.parent))

try:
    from config import *
except ImportError:
    print("⚠️  Run from project root")
    sys.exit(1)


def load_data():
    """Load processed market data"""
    print("📥 Loading data...")
    
    parquet_path = PROCESSED_DATA_DIR / "market_data_full.parquet"
    csv_path = PROCESSED_DATA_DIR / "market_data_full.csv"
    
    if parquet_path.exists():
        df = pd.read_parquet(parquet_path)
        print(f"✅ Loaded {len(df):,} items from Parquet")
    elif csv_path.exists():
        df = pd.read_csv(csv_path)
        print(f"✅ Loaded {len(df):,} items from CSV")
    else:
        print("❌ No processed data found!")
        print("   Run: python 2_processing/data_merger.py")
        return None
    
    return df


def basic_statistics(df):
    """Display basic statistics"""
    print("\n" + "=" * 70)
    print("📊 BASIC STATISTICS")
    print("=" * 70)
    
    print(f"\n📈 Dataset Overview:")
    print(f"   Total items: {len(df):,}")
    print(f"   Games: {df['game_name'].nunique()}")
    print(f"   Items with prices: {df['has_price_data'].sum():,} ({df['has_price_data'].mean()*100:.1f}%)")
    print(f"   Total market volume: {df['volume'].sum():,}")
    print(f"   Total listings: {df['sell_listings'].sum():,}")
    
    # Filter to items with prices
    priced = df[df['lowest_price'] > 0]
    
    print(f"\n💰 Price Distribution:")
    print(f"   Average: ${priced['lowest_price'].mean():.2f}")
    print(f"   Median: ${priced['lowest_price'].median():.2f}")
    print(f"   Std Dev: ${priced['lowest_price'].std():.2f}")
    print(f"   Min: ${priced['lowest_price'].min():.2f}")
    print(f"   Max: ${priced['lowest_price'].max():.2f}")
    print(f"   25th percentile: ${priced['lowest_price'].quantile(0.25):.2f}")
    print(f"   75th percentile: ${priced['lowest_price'].quantile(0.75):.2f}")
    print(f"   95th percentile: ${priced['lowest_price'].quantile(0.95):.2f}")


def game_comparison(df):
    """Compare markets across different games"""
    print("\n" + "=" * 70)
    print("🎮 GAME MARKET COMPARISON")
    print("=" * 70)
    
    game_stats = df.groupby('game_name').agg({
        'item_id': 'count',
        'lowest_price': ['mean', 'median', 'max'],
        'volume': 'sum',
        'sell_listings': 'sum'
    }).round(2)
    
    game_stats.columns = ['Items', 'Avg Price', 'Med Price', 'Max Price', 'Total Volume', 'Total Listings']
    game_stats = game_stats.sort_values('Total Volume', ascending=False)
    
    print(f"\n📊 Market Statistics by Game:")
    print(game_stats.to_string())
    
    # Market health indicators
    print(f"\n💹 Market Health Indicators:")
    for game in df['game_name'].unique():
        game_df = df[df['game_name'] == game]
        priced_items = game_df[game_df['lowest_price'] > 0]
        
        if len(priced_items) > 0:
            avg_volume = priced_items['volume'].mean()
            avg_listings = priced_items['sell_listings'].mean()
            price_volatility = priced_items['lowest_price'].std() / priced_items['lowest_price'].mean()
            
            print(f"\n   {game}:")
            print(f"      Avg daily volume: {avg_volume:.0f}")
            print(f"      Avg listings: {avg_listings:.0f}")
            print(f"      Price volatility: {price_volatility:.2f}")


def price_categories_analysis(df):
    """Analyze items by price category"""
    print("\n" + "=" * 70)
    print("💎 PRICE CATEGORY ANALYSIS")
    print("=" * 70)
    
    priced = df[df['lowest_price'] > 0]
    
    if 'price_category' in priced.columns:
        category_dist = priced['price_category'].value_counts().sort_index()
        
        print(f"\n📊 Items by Price Category:")
        for category, count in category_dist.items():
            pct = (count / len(priced)) * 100
            bar = '█' * int(pct / 2)
            print(f"   {str(category):.<15} {bar:.<50} {count:>6,} ({pct:>5.1f}%)")
    
    # Custom price ranges
    print(f"\n💰 Custom Price Ranges:")
    ranges = [
        (0, 0.1, 'Under $0.10'),
        (0.1, 1, '$0.10 - $1'),
        (1, 5, '$1 - $5'),
        (5, 10, '$5 - $10'),
        (10, 50, '$10 - $50'),
        (50, 100, '$50 - $100'),
        (100, 500, '$100 - $500'),
        (500, float('inf'), 'Over $500')
    ]
    
    for low, high, label in ranges:
        count = ((priced['lowest_price'] >= low) & (priced['lowest_price'] < high)).sum()
        pct = (count / len(priced)) * 100
        avg_price = priced[(priced['lowest_price'] >= low) & (priced['lowest_price'] < high)]['lowest_price'].mean()
        print(f"   {label:.<20} {count:>6,} items ({pct:>5.1f}%) - Avg: ${avg_price:.2f}")


def top_items_analysis(df):
    """Analyze top items by various metrics"""
    print("\n" + "=" * 70)
    print("🏆 TOP ITEMS ANALYSIS")
    print("=" * 70)
    
    priced = df[df['lowest_price'] > 0]
    
    print(f"\n💎 Top 15 Most Expensive Items:")
    top_expensive = priced.nlargest(15, 'lowest_price')[
        ['market_name', 'game_name', 'lowest_price', 'volume', 'sell_listings']
    ]
    for idx, row in enumerate(top_expensive.itertuples(), 1):
        print(f"   {idx:2d}. ${row.lowest_price:>8,.2f} - {row.market_name[:45]}")
        print(f"       Game: {row.game_name} | Vol: {row.volume} | Listings: {row.sell_listings}")
    
    print(f"\n🔥 Top 15 Most Traded Items (by volume):")
    top_volume = priced.nlargest(15, 'volume')[
        ['market_name', 'game_name', 'lowest_price', 'volume', 'sell_listings']
    ]
    for idx, row in enumerate(top_volume.itertuples(), 1):
        print(f"   {idx:2d}. Vol: {row.volume:>6,} - {row.market_name[:45]}")
        print(f"       Game: {row.game_name} | Price: ${row.lowest_price:.2f} | Listings: {row.sell_listings}")
    
    print(f"\n📊 Top 15 Most Listed Items:")
    top_listings = priced.nlargest(15, 'sell_listings')[
        ['market_name', 'game_name', 'lowest_price', 'volume', 'sell_listings']
    ]
    for idx, row in enumerate(top_listings.itertuples(), 1):
        print(f"   {idx:2d}. Listings: {row.sell_listings:>6,} - {row.market_name[:45]}")
        print(f"       Game: {row.game_name} | Price: ${row.lowest_price:.2f} | Vol: {row.volume}")


def rarity_analysis(df):
    """Analyze items by rarity (CS:GO specific)"""
    print("\n" + "=" * 70)
    print("⭐ RARITY ANALYSIS (CS:GO)")
    print("=" * 70)
    
    csgo = df[df['game_key'] == 'csgo']
    
    if 'rarity' in csgo.columns:
        csgo_priced = csgo[csgo['lowest_price'] > 0]
        
        if not csgo_priced.empty:
            rarity_stats = csgo_priced.groupby('rarity').agg({
                'item_id': 'count',
                'lowest_price': ['mean', 'median', 'min', 'max'],
                'volume': 'sum'
            }).round(2)
            
            print(f"\n📊 CS:GO Items by Rarity:")
            print(rarity_stats.to_string())
            
            # Rarity vs Price correlation
            print(f"\n💎 Average Price by Rarity:")
            rarity_prices = csgo_priced.groupby('rarity')['lowest_price'].mean().sort_values(ascending=False)
            for rarity, price in rarity_prices.head(10).items():
                count = (csgo_priced['rarity'] == rarity).sum()
                print(f"   {rarity:.<30} ${price:>8,.2f} ({count:,} items)")


def market_insights(df):
    """Generate key market insights"""
    print("\n" + "=" * 70)
    print("💡 KEY MARKET INSIGHTS")
    print("=" * 70)
    
    priced = df[df['lowest_price'] > 0]
    
    insights = []
    
    # 1. Market size
    total_value = (priced['lowest_price'] * priced['sell_listings']).sum()
    insights.append(f"1. Total market value: ${total_value:,.0f} (based on current listings)")
    
    # 2. Most active game
    game_volumes = df.groupby('game_name')['volume'].sum()
    most_active = game_volumes.idxmax()
    insights.append(f"2. Most active market: {most_active} ({game_volumes.max():,} daily trades)")
    
    # 3. Average item price
    avg_price = priced['lowest_price'].mean()
    insights.append(f"3. Average item price: ${avg_price:.2f}")
    
    # 4. Price concentration
    items_under_1 = (priced['lowest_price'] < 1).sum()
    pct_under_1 = (items_under_1 / len(priced)) * 100
    insights.append(f"4. {pct_under_1:.1f}% of items are priced under $1")
    
    # 5. Volume concentration
    top_10_pct_volume = priced.nlargest(int(len(priced) * 0.1), 'volume')['volume'].sum()
    total_volume = priced['volume'].sum()
    pct_concentration = (top_10_pct_volume / total_volume) * 100
    insights.append(f"5. Top 10% of items account for {pct_concentration:.1f}% of trading volume")
    
    # 6. Liquidity
    high_volume_items = (priced['volume'] > 100).sum()
    pct_liquid = (high_volume_items / len(priced)) * 100
    insights.append(f"6. Only {pct_liquid:.1f}% of items have >100 daily trades (high liquidity)")
    
    # 7. Supply analysis
    oversupplied = (priced['sell_listings'] > 1000).sum()
    insights.append(f"7. {oversupplied:,} items have >1000 listings (potentially oversupplied)")
    
    # 8. Rare expensive items
    rare_expensive = ((priced['lowest_price'] > 100) & (priced['sell_listings'] < 100)).sum()
    insights.append(f"8. {rare_expensive:,} items are expensive (>$100) AND rare (<100 listings)")
    
    # 9. Best trading opportunities (high volume + reasonable price)
    good_trades = ((priced['volume'] > 50) & 
                   (priced['lowest_price'] > 1) & 
                   (priced['lowest_price'] < 50)).sum()
    insights.append(f"9. {good_trades:,} items have good trading potential (vol>50, $1-$50)")
    
    # 10. Market efficiency
    if 'median_price' in priced.columns:
        spread = ((priced['median_price'] - priced['lowest_price']) / priced['lowest_price']).mean()
        insights.append(f"10. Average price spread: {spread*100:.1f}% (median vs lowest)")
    
    for insight in insights:
        print(f"   {insight}")


def investment_opportunities(df):
    """Identify potential investment opportunities"""
    print("\n" + "=" * 70)
    print("📈 POTENTIAL INVESTMENT OPPORTUNITIES")
    print("=" * 70)
    
    priced = df[df['lowest_price'] > 0].copy()
    
    # Calculate investment score
    # High volume + low listings + reasonable price = good opportunity
    priced['investment_score'] = (
        (priced['volume'] / (priced['sell_listings'] + 1)) *
        np.log1p(priced['volume']) /
        np.log1p(priced['lowest_price'])
    )
    
    # Filter for reasonable price range ($1-$100)
    investment_candidates = priced[
        (priced['lowest_price'] >= 1) &
        (priced['lowest_price'] <= 100) &
        (priced['volume'] > 10)
    ]
    
    top_investments = investment_candidates.nlargest(15, 'investment_score')[
        ['market_name', 'game_name', 'lowest_price', 'volume', 'sell_listings', 'investment_score']
    ]
    
    print(f"\n🎯 Top 15 Investment Candidates:")
    print("   (High volume, low supply, good liquidity)")
    for idx, row in enumerate(top_investments.itertuples(), 1):
        print(f"\n   {idx:2d}. {row.market_name[:50]}")
        print(f"       Game: {row.game_name}")
        print(f"       Price: ${row.lowest_price:.2f} | Volume: {row.volume} | Listings: {row.sell_listings}")
        print(f"       Score: {row.investment_score:.2f}")


def export_summary_report(df):
    """Export a text summary report"""
    report_path = PROCESSED_DATA_DIR / "market_analysis_report.txt"
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("=" * 70 + "\n")
        f.write("STEAM MARKET ANALYSIS REPORT\n")
        f.write(f"Generated: {pd.Timestamp.now()}\n")
        f.write("=" * 70 + "\n\n")
        
        f.write(f"Dataset: {len(df):,} items\n")
        f.write(f"Items with prices: {df['has_price_data'].sum():,}\n")
        f.write(f"Games: {df['game_name'].nunique()}\n")
        f.write(f"Total market volume: {df['volume'].sum():,}\n\n")
        
        priced = df[df['lowest_price'] > 0]
        f.write(f"Average price: ${priced['lowest_price'].mean():.2f}\n")
        f.write(f"Median price: ${priced['lowest_price'].median():.2f}\n")
        f.write(f"Max price: ${priced['lowest_price'].max():.2f}\n\n")
        
        f.write("Top 10 Most Expensive Items:\n")
        top_10 = priced.nlargest(10, 'lowest_price')
        for idx, row in enumerate(top_10.itertuples(), 1):
            f.write(f"{idx:2d}. ${row.lowest_price:>8,.2f} - {row.market_name}\n")
    
    print(f"\n📄 Report exported to: {report_path}")


def main():
    """Run all analyses"""
    print("=" * 70)
    print("📊 STEAM MARKET - EXPLORATORY ANALYSIS")
    print("=" * 70)
    
    # Load data
    df = load_data()
    if df is None:
        return
    
    # Run analyses
    basic_statistics(df)
    game_comparison(df)
    price_categories_analysis(df)
    top_items_analysis(df)
    
    # CS:GO specific
    if 'csgo' in df['game_key'].values:
        rarity_analysis(df)
    
    market_insights(df)
    investment_opportunities(df)
    
    # Export report
    export_summary_report(df)
    
    print("\n" + "=" * 70)
    print("✅ ANALYSIS COMPLETE!")
    print("=" * 70)
    print("\n📚 Next steps:")
    print("   1. Open Jupyter notebooks for deeper analysis")
    print("   2. Build price prediction models")
    print("   3. Create visualizations")
    print("   4. Analyze time-series data (if historical data collected)")
    print("\n💡 Use these insights for your project report!")
    print("=" * 70)


if __name__ == "__main__":
    main()