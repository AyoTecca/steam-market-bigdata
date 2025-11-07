"""
Data Visualizer
Creates charts and visualizations
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import sys
import numpy as np

sys.path.append(str(Path(__file__).parent.parent))

try:
    from config import *
except ImportError:
    print("⚠️  Run from project root")
    sys.exit(1)

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 6)
plt.rcParams['font.size'] = 10

# Create analysis output directory if not defined in config
ANALYSIS_OUTPUT_DIR = PROCESSED_DATA_DIR.parent / "analysis" / "visualizations"
ANALYSIS_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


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


def plot_price_distribution(df):
    """Plot price distribution"""
    print("\n📊 Creating price distribution plot...")
    
    priced = df[df['lowest_price'] > 0]
    
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    # Histogram
    axes[0].hist(priced['lowest_price'], bins=50, edgecolor='black', alpha=0.7)
    axes[0].set_xlabel('Price ($)')
    axes[0].set_ylabel('Number of Items')
    axes[0].set_title('Price Distribution (Linear Scale)')
    axes[0].grid(True, alpha=0.3)
    
    # Log scale
    axes[1].hist(np.log10(priced['lowest_price'] + 0.01), bins=50, edgecolor='black', alpha=0.7, color='orange')
    axes[1].set_xlabel('Log10(Price)')
    axes[1].set_ylabel('Number of Items')
    axes[1].set_title('Price Distribution (Log Scale)')
    axes[1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    output_path = ANALYSIS_OUTPUT_DIR / "price_distribution.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"   ✅ Saved to {output_path}")
    plt.close()


def plot_volume_distribution(df):
    """Plot volume distribution"""
    print("\n📊 Creating volume distribution plot...")
    
    priced = df[df['volume'] > 0]
    
    plt.figure(figsize=(12, 6))
    plt.hist(np.log10(priced['volume'] + 1), bins=50, edgecolor='black', alpha=0.7, color='green')
    plt.xlabel('Log10(Daily Volume)')
    plt.ylabel('Number of Items')
    plt.title('Trading Volume Distribution')
    plt.grid(True, alpha=0.3)
    
    output_path = ANALYSIS_OUTPUT_DIR / "volume_distribution.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"   ✅ Saved to {output_path}")
    plt.close()


def plot_price_vs_volume(df):
    """Plot price vs volume scatter"""
    print("\n📊 Creating price vs volume scatter plot...")
    
    priced = df[(df['lowest_price'] > 0) & (df['volume'] > 0)].sample(n=min(5000, len(df)))
    
    plt.figure(figsize=(12, 6))
    plt.scatter(
        np.log10(priced['lowest_price']),
        np.log10(priced['volume']),
        alpha=0.5,
        s=10
    )
    plt.xlabel('Log10(Price)')
    plt.ylabel('Log10(Volume)')
    plt.title('Price vs Trading Volume')
    plt.grid(True, alpha=0.3)
    
    output_path = ANALYSIS_OUTPUT_DIR / "price_vs_volume.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"   ✅ Saved to {output_path}")
    plt.close()


def plot_game_comparison(df):
    """Compare games"""
    print("\n📊 Creating game comparison plot...")
    
    game_stats = df.groupby('game_name').agg({
        'item_id': 'count',
        'lowest_price': 'mean',
        'volume': 'sum'
    }).reset_index()
    
    game_stats.columns = ['Game', 'Items', 'Avg Price', 'Total Volume']
    game_stats = game_stats.sort_values('Total Volume', ascending=False)
    
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    
    # Items per game
    axes[0].barh(game_stats['Game'], game_stats['Items'])
    axes[0].set_xlabel('Number of Items')
    axes[0].set_title('Items per Game')
    axes[0].grid(True, alpha=0.3, axis='x')
    
    # Average price
    axes[1].barh(game_stats['Game'], game_stats['Avg Price'], color='orange')
    axes[1].set_xlabel('Average Price ($)')
    axes[1].set_title('Average Item Price')
    axes[1].grid(True, alpha=0.3, axis='x')
    
    # Total volume
    axes[2].barh(game_stats['Game'], game_stats['Total Volume'], color='green')
    axes[2].set_xlabel('Total Daily Volume')
    axes[2].set_title('Market Activity')
    axes[2].grid(True, alpha=0.3, axis='x')
    
    plt.tight_layout()
    
    output_path = ANALYSIS_OUTPUT_DIR / "game_comparison.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"   ✅ Saved to {output_path}")
    plt.close()


def plot_top_items(df):
    """Plot top items by various metrics"""
    print("\n📊 Creating top items plot...")
    
    priced = df[df['lowest_price'] > 0]
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Top by price
    top_price = priced.nlargest(15, 'lowest_price')
    axes[0, 0].barh(range(len(top_price)), top_price['lowest_price'])
    axes[0, 0].set_yticks(range(len(top_price)))
    axes[0, 0].set_yticklabels([name[:30] for name in top_price['market_name']], fontsize=8)
    axes[0, 0].set_xlabel('Price ($)')
    axes[0, 0].set_title('Top 15 Most Expensive Items')
    axes[0, 0].grid(True, alpha=0.3, axis='x')
    
    # Top by volume
    top_volume = priced.nlargest(15, 'volume')
    axes[0, 1].barh(range(len(top_volume)), top_volume['volume'], color='green')
    axes[0, 1].set_yticks(range(len(top_volume)))
    axes[0, 1].set_yticklabels([name[:30] for name in top_volume['market_name']], fontsize=8)
    axes[0, 1].set_xlabel('Daily Volume')
    axes[0, 1].set_title('Top 15 Most Traded Items')
    axes[0, 1].grid(True, alpha=0.3, axis='x')
    
    # Top by listings
    top_listings = priced.nlargest(15, 'sell_listings')
    axes[1, 0].barh(range(len(top_listings)), top_listings['sell_listings'], color='orange')
    axes[1, 0].set_yticks(range(len(top_listings)))
    axes[1, 0].set_yticklabels([name[:30] for name in top_listings['market_name']], fontsize=8)
    axes[1, 0].set_xlabel('Active Listings')
    axes[1, 0].set_title('Top 15 Most Listed Items')
    axes[1, 0].grid(True, alpha=0.3, axis='x')
    
    # Price categories
    price_cats = pd.cut(
        priced['lowest_price'],
        bins=[0, 1, 5, 50, 500, float('inf')],
        labels=['<$1', '$1-5', '$5-50', '$50-500', '$500+']
    ).value_counts().sort_index()
    
    axes[1, 1].bar(range(len(price_cats)), price_cats.values, color='purple')
    axes[1, 1].set_xticks(range(len(price_cats)))
    axes[1, 1].set_xticklabels(price_cats.index)
    axes[1, 1].set_ylabel('Number of Items')
    axes[1, 1].set_title('Items by Price Range')
    axes[1, 1].grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    
    output_path = ANALYSIS_OUTPUT_DIR / "top_items.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"   ✅ Saved to {output_path}")
    plt.close()


def plot_market_overview(df):
    """Create market overview dashboard"""
    print("\n📊 Creating market overview dashboard...")
    
    priced = df[df['lowest_price'] > 0]
    
    fig = plt.figure(figsize=(16, 10))
    gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
    
    # Title
    fig.suptitle('Steam Community Market Overview Dashboard', fontsize=16, fontweight='bold')
    
    # 1. Price distribution (top left)
    ax1 = fig.add_subplot(gs[0, :2])
    ax1.hist(priced['lowest_price'], bins=50, edgecolor='black', alpha=0.7)
    ax1.set_xlabel('Price ($)')
    ax1.set_ylabel('Count')
    ax1.set_title('Price Distribution')
    ax1.set_xlim(0, priced['lowest_price'].quantile(0.95))
    
    # 2. Key metrics (top right)
    ax2 = fig.add_subplot(gs[0, 2])
    ax2.axis('off')
    metrics_text = f"""
    KEY METRICS
    
    Total Items: {len(df):,}
    
    With Prices: {len(priced):,}
    
    Total Volume: {priced['volume'].sum():,.0f}
    
    Avg Price: ${priced['lowest_price'].mean():.2f}
    
    Median Price: ${priced['lowest_price'].median():.2f}
    
    Max Price: ${priced['lowest_price'].max():.2f}
    """
    ax2.text(0.1, 0.5, metrics_text, fontsize=11, family='monospace', verticalalignment='center')
    
    # 3. Volume by game (middle left)
    ax3 = fig.add_subplot(gs[1, :])
    game_vols = df.groupby('game_name')['volume'].sum().sort_values(ascending=True)
    ax3.barh(game_vols.index, game_vols.values, color='green', alpha=0.7)
    ax3.set_xlabel('Total Daily Volume')
    ax3.set_title('Trading Volume by Game')
    ax3.grid(True, alpha=0.3, axis='x')
    
    # 4. Price vs Volume scatter (bottom left)
    ax4 = fig.add_subplot(gs[2, 0])
    sample = priced.sample(n=min(2000, len(priced)))
    ax4.scatter(sample['lowest_price'], sample['volume'], alpha=0.3, s=5)
    ax4.set_xlabel('Price ($)')
    ax4.set_ylabel('Volume')
    ax4.set_title('Price vs Volume')
    ax4.set_xscale('log')
    ax4.set_yscale('log')
    
    # 5. Liquidity distribution (bottom middle)
    ax5 = fig.add_subplot(gs[2, 1])
    liquidity_bins = pd.cut(
        priced['volume'],
        bins=[0, 10, 100, 1000, float('inf')],
        labels=['Low\n(<10)', 'Medium\n(10-100)', 'High\n(100-1K)', 'Very High\n(>1K)']
    ).value_counts().sort_index()
    ax5.bar(range(len(liquidity_bins)), liquidity_bins.values, color=['red', 'yellow', 'lightgreen', 'darkgreen'])
    ax5.set_xticks(range(len(liquidity_bins)))
    ax5.set_xticklabels(liquidity_bins.index)
    ax5.set_ylabel('Number of Items')
    ax5.set_title('Market Liquidity')
    ax5.grid(True, alpha=0.3, axis='y')
    
    # 6. Top games pie (bottom right)
    ax6 = fig.add_subplot(gs[2, 2])
    game_items = df['game_name'].value_counts().head(5)
    colors = plt.cm.Set3(range(len(game_items)))
    ax6.pie(game_items.values, labels=game_items.index, autopct='%1.1f%%', colors=colors, startangle=90)
    ax6.set_title('Items by Game')
    
    output_path = ANALYSIS_OUTPUT_DIR / "market_overview_dashboard.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"   ✅ Saved to {output_path}")
    plt.close()


def main():
    """Generate all visualizations"""
    print("=" * 70)
    print("📊 STEAM MARKET - DATA VISUALIZER")
    print("=" * 70)
    
    # Load data
    df = load_data()
    
    # Generate plots
    print("\n🎨 Generating visualizations...")
    print(f"📁 Output directory: {ANALYSIS_OUTPUT_DIR}")
    
    try:
        plot_price_distribution(df)
        plot_volume_distribution(df)
        plot_price_vs_volume(df)
        plot_game_comparison(df)
        plot_top_items(df)
        plot_market_overview(df)
        
        print("\n" + "=" * 70)
        print("✅ ALL VISUALIZATIONS CREATED!")
        print("=" * 70)
        print(f"\n📁 Saved to: {ANALYSIS_OUTPUT_DIR}/")
        print("\n📊 Generated plots:")
        print("   1. price_distribution.png")
        print("   2. volume_distribution.png")
        print("   3. price_vs_volume.png")
        print("   4. game_comparison.png")
        print("   5. top_items.png")
        print("   6. market_overview_dashboard.png")
        print("\n💡 Use these in your presentation and report!")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n❌ Error creating visualizations: {e}")
        print("   Make sure matplotlib and seaborn are installed:")
        print("   pip install matplotlib seaborn")


if __name__ == "__main__":
    main()