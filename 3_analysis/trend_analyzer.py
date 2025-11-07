"""
Trend Analyzer
Analyzes market trends and patterns
"""

import pandas as pd
import numpy as np
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent))

try:
    from config import *
except ImportError:
    print("⚠️  Run from project root")
    sys.exit(1)


def load_data():
    """Load processed data"""
    print("📥 Loading data...")
    
    parquet_path = PROCESSED_DATA_DIR / "market_data_full.parquet"
    if parquet_path.exists():
        df = pd.read_parquet(parquet_path)
    else:
        csv_path = PROCESSED_DATA_DIR / "market_data_full.csv"
        df = pd.read_csv(csv_path)
    
    print(f"✅ Loaded {len(df):,} items")
    return df


def analyze_price_trends(df):
    """Analyze price distribution trends"""
    print("\n" + "=" * 70)
    print("📈 PRICE TREND ANALYSIS")
    print("=" * 70)
    
    priced = df[df['lowest_price'] > 0]
    
    # Price ranges
    ranges = [
        (0, 0.5, 'Micro (<$0.50)'),
        (0.5, 5, 'Budget ($0.50-$5)'),
        (5, 50, 'Standard ($5-$50)'),
        (50, 500, 'Premium ($50-$500)'),
        (500, float('inf'), 'Luxury ($500+)')
    ]
    
    print(f"\n💰 Price Distribution:")
    for low, high, label in ranges:
        count = ((priced['lowest_price'] >= low) & (priced['lowest_price'] < high)).sum()
        pct = (count / len(priced)) * 100
        avg_vol = priced[(priced['lowest_price'] >= low) & (priced['lowest_price'] < high)]['volume'].mean()
        
        bar = '█' * int(pct / 2)
        print(f"   {label:.<25} {bar:.<50} {pct:>5.1f}% | Avg Vol: {avg_vol:.0f}")


def analyze_volume_trends(df):
    """Analyze trading volume patterns"""
    print("\n" + "=" * 70)
    print("📊 VOLUME TREND ANALYSIS")
    print("=" * 70)
    
    # Volume concentration
    total_volume = df['volume'].sum()
    
    # Top 10% by volume
    top_10_pct = df.nlargest(int(len(df) * 0.1), 'volume')
    top_10_volume = top_10_pct['volume'].sum()
    
    print(f"\n🔥 Volume Concentration:")
    print(f"   Total market volume: {total_volume:,}")
    print(f"   Top 10% items volume: ({top_10_volume/total_volume*100:.1f}%)")
    print(f"   Bottom 90% items volume: {total_volume - top_10_volume:,} ({(total_volume - top_10_volume)/total_volume*100:.1f}%)")
    
    # Volume by game
    print(f"\n🎮 Volume by Game:")
    game_volumes = df.groupby('game_name')['volume'].sum().sort_values(ascending=False)
    for game, vol in game_volumes.items():
        pct = (vol / total_volume) * 100
        bar = '█' * int(pct / 2)
        print(f"   {game:.<25} {bar:.<50} {vol:>10,} ({pct:>5.1f}%)")


def analyze_market_efficiency(df):
    """Analyze market efficiency metrics"""
    print("\n" + "=" * 70)
    print("⚖️  MARKET EFFICIENCY ANALYSIS")
    print("=" * 70)
    
    priced = df[df['lowest_price'] > 0]
    
    # Liquidity analysis
    high_liquidity = (priced['volume'] > 100).sum()
    medium_liquidity = ((priced['volume'] > 10) & (priced['volume'] <= 100)).sum()
    low_liquidity = (priced['volume'] <= 10).sum()
    
    print(f"\n💧 Liquidity Distribution:")
    print(f"   High liquidity (>100 vol):    {high_liquidity:>6,} ({high_liquidity/len(priced)*100:>5.1f}%)")
    print(f"   Medium liquidity (10-100):    {medium_liquidity:>6,} ({medium_liquidity/len(priced)*100:>5.1f}%)")
    print(f"   Low liquidity (<10):          {low_liquidity:>6,} ({low_liquidity/len(priced)*100:>5.1f}%)")
    
    # Price spread analysis (if we have median price)
    if 'median_price' in priced.columns:
        priced_with_spread = priced[priced['median_price'] > 0].copy()
        priced_with_spread['spread'] = (priced_with_spread['median_price'] - priced_with_spread['lowest_price']) / priced_with_spread['lowest_price']
        
        avg_spread = priced_with_spread['spread'].mean() * 100
        print(f"\n💹 Price Spread:")
        print(f"   Average spread (median vs lowest): {avg_spread:.2f}%")


def identify_hot_items(df):
    """Identify trending/hot items"""
    print("\n" + "=" * 70)
    print("🔥 HOT ITEMS IDENTIFICATION")
    print("=" * 70)
    
    priced = df[df['lowest_price'] > 0].copy()
    
    # Hot items = high volume + reasonable price
    priced['hot_score'] = (
        np.log1p(priced['volume']) * 
        (1 / (np.log1p(priced['lowest_price']) + 1))
    )
    
    hot_items = priced.nlargest(10, 'hot_score')
    
    print(f"\n🔥 Top 10 Hot Items:")
    for idx, row in enumerate(hot_items.itertuples(), 1):
        print(f"\n   {idx:2d}. {row.market_name[:50]}")
        print(f"       Game: {row.game_name}")
        print(f"       Price: ${row.lowest_price:.2f} | Volume: {row.volume:,} | Listings: {row.sell_listings:,}")


def identify_emerging_trends(df):
    """Identify emerging market trends"""
    print("\n" + "=" * 70)
    print("🌟 EMERGING TRENDS")
    print("=" * 70)
    
    priced = df[df['lowest_price'] > 0].copy()
    
    # Undervalued items (high volume, low listings)
    priced['undervalued_score'] = priced['volume'] / (priced['sell_listings'] + 1)
    undervalued = priced[
        (priced['lowest_price'].between(5, 100)) &
        (priced['volume'] > 20)
    ].nlargest(10, 'undervalued_score')
    
    print(f"\n💎 Potentially Undervalued Items:")
    for idx, row in enumerate(undervalued.itertuples(), 1):
        print(f"\n   {idx:2d}. {row.market_name[:50]}")
        print(f"       Price: ${row.lowest_price:.2f}")
        print(f"       Volume: {row.volume:,} | Listings: {row.sell_listings:,}")
        print(f"       Volume/Listing Ratio: {row.undervalued_score:.2f}")


def analyze_game_health(df):
    """Analyze health of each game's market"""
    print("\n" + "=" * 70)
    print("🏥 GAME MARKET HEALTH")
    print("=" * 70)
    
    for game in df['game_name'].unique():
        game_df = df[df['game_name'] == game]
        priced = game_df[game_df['lowest_price'] > 0]
        
        if len(priced) > 0:
            # Health metrics
            total_items = len(game_df)
            total_volume = priced['volume'].sum()
            avg_price = priced['lowest_price'].mean()
            median_price = priced['lowest_price'].median()
            high_volume_items = (priced['volume'] > 50).sum()
            
            print(f"\n🎮 {game}:")
            print(f"   Items: {total_items:,}")
            print(f"   Total daily volume: {total_volume:,}")
            print(f"   Avg price: ${avg_price:.2f} | Median: ${median_price:.2f}")
            print(f"   High-volume items (>50 vol): {high_volume_items:,} ({high_volume_items/len(priced)*100:.1f}%)")
            
            # Market health score
            health_score = (
                np.log1p(total_volume) * 0.4 +
                (high_volume_items / len(priced)) * 100 * 0.3 +
                (1 / (avg_price / median_price)) * 10 * 0.3
            )
            
            health = "🟢 Healthy" if health_score > 15 else "🟡 Moderate" if health_score > 10 else "🔴 Weak"
            print(f"   Market health: {health} (score: {health_score:.1f})")


def generate_insights_report(df):
    """Generate key insights"""
    print("\n" + "=" * 70)
    print("💡 KEY INSIGHTS & RECOMMENDATIONS")
    print("=" * 70)
    
    priced = df[df['lowest_price'] > 0]
    
    insights = []
    
    # 1. Market concentration
    top_1_pct = priced.nlargest(int(len(priced) * 0.01), 'volume')
    top_1_volume = top_1_pct['volume'].sum()
    total_volume = priced['volume'].sum()
    concentration = (top_1_volume / total_volume) * 100
    
    insights.append(f"Market Concentration: Top 1% of items account for {concentration:.1f}% of volume")
    
    # 2. Price accessibility
    affordable = (priced['lowest_price'] < 5).sum()
    affordable_pct = (affordable / len(priced)) * 100
    insights.append(f"Price Accessibility: {affordable_pct:.1f}% of items are under $5 (accessible to most traders)")
    
    # 3. Liquidity crisis
    illiquid = (priced['volume'] < 5).sum()
    illiquid_pct = (illiquid / len(priced)) * 100
    if illiquid_pct > 50:
        insights.append(f"⚠️  Liquidity Issue: {illiquid_pct:.1f}% of items have very low volume (<5 daily trades)")
    
    # 4. Most active market
    game_volumes = df.groupby('game_name')['volume'].sum()
    most_active = game_volumes.idxmax()
    insights.append(f"Most Active Market: {most_active} dominates with {game_volumes.max():,} daily trades")
    
    # 5. Investment opportunities
    good_investments = priced[
        (priced['volume'] > 50) &
        (priced['lowest_price'].between(5, 100)) &
        (priced['sell_listings'] < 1000)
    ]
    insights.append(f"Investment Pool: {len(good_investments):,} items show good trading potential")
    
    # Print insights
    for i, insight in enumerate(insights, 1):
        print(f"\n   {i}. {insight}")
    
    # Recommendations
    print(f"\n📋 Recommendations:")
    print(f"   • Focus trading on top 10% of items for best liquidity")
    print(f"   • Items in $5-$50 range offer best risk/reward ratio")
    print(f"   • {most_active} market is most suitable for active trading")
    print(f"   • Avoid items with <10 daily volume unless long-term hold")


def main():
    """Run all trend analyses"""
    print("=" * 70)
    print("📈 STEAM MARKET - TREND ANALYZER")
    print("=" * 70)
    
    # Load data
    df = load_data()
    
    # Run analyses
    analyze_price_trends(df)
    analyze_volume_trends(df)
    analyze_market_efficiency(df)
    identify_hot_items(df)
    identify_emerging_trends(df)
    analyze_game_health(df)
    generate_insights_report(df)
    
    # Summary
    print("\n" + "=" * 70)
    print("✅ TREND ANALYSIS COMPLETE!")
    print("=" * 70)
    print("\n📚 Use these insights for:")
    print("   • Identifying trading opportunities")
    print("   • Understanding market dynamics")
    print("   • Making investment decisions")
    print("   • Your project report conclusions")
    print("=" * 70)


if __name__ == "__main__":
    main()