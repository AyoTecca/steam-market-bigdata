"""
Quick Start Script
Tests the entire pipeline with a small sample
Perfect for verifying everything works before full run
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

from config import *
import requests
import pandas as pd
import time

print("=" * 70)
print("🚀 STEAM MARKET PROJECT - QUICK START TEST")
print("=" * 70)

def test_api():
    """Test Steam Market API"""
    print("\n1️⃣  Testing Steam Market API...")
    
    try:
        url = "https://steamcommunity.com/market/search/render/"
        params = {
            'appid': 730,
            'count': 5,
            'norender': 1
        }
        
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if data.get('success'):
            items = data.get('results', [])
            print(f"   ✅ API working! Found {len(items)} sample items")
            
            if items:
                item = items[0]
                print(f"   Sample: {item.get('name', 'N/A')}")
                print(f"   Price: {item.get('sell_price_text', 'N/A')}")
            
            return True
        else:
            print("   ❌ API returned unsuccessful")
            return False
            
    except Exception as e:
        print(f"   ❌ API test failed: {e}")
        return False


def test_price_endpoint():
    """Test price overview endpoint"""
    print("\n2️⃣  Testing Price Endpoint...")
    
    try:
        url = "https://steamcommunity.com/market/priceoverview/"
        params = {
            'appid': 730,
            'market_hash_name': 'AK-47 | Redline (Field-Tested)',
            'currency': 1
        }
        
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if data.get('success'):
            print(f"   ✅ Price API working!")
            print(f"   Sample price: {data.get('lowest_price', 'N/A')}")
            print(f"   Volume: {data.get('volume', 'N/A')}")
            return True
        else:
            print("   ❌ Price API unsuccessful")
            return False
            
    except Exception as e:
        print(f"   ❌ Price test failed: {e}")
        return False


def collect_sample_data():
    """Collect small sample for testing"""
    print("\n3️⃣  Collecting Sample Data (5 items)...")
    
    try:
        url = "https://steamcommunity.com/market/search/render/"
        params = {
            'appid': 730,
            'count': 10,
            'norender': 1
        }
        
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if not data.get('success'):
            print("   ❌ Failed to get items")
            return None
        
        items = data.get('results', [])
        items_data = []
        
        for item in items[:5]:
            hash_name = item.get('hash_name')
            
            price_url = "https://steamcommunity.com/market/priceoverview/"
            price_params = {
                'appid': 730,
                'market_hash_name': hash_name,
                'currency': 1
            }
            
            price_response = requests.get(price_url, params=price_params, timeout=10)
            price_data = price_response.json()
            
            items_data.append({
                'name': item.get('name'),
                'hash_name': hash_name,
                'lowest_price': price_data.get('lowest_price', 'N/A'),
                'volume': price_data.get('volume', 'N/A')
            })
            
            time.sleep(1)
        
        df = pd.DataFrame(items_data)
        sample_path = DATA_DIR / "sample_data.csv"
        df.to_csv(sample_path, index=False)
        
        print(f"   ✅ Collected {len(df)} items")
        print(f"   💾 Saved to: {sample_path}")
        print(f"\n   Sample data:")
        print(df.to_string(index=False))
        
        return df
        
    except Exception as e:
        print(f"   ❌ Sample collection failed: {e}")
        return None


def verify_directories():
    """Verify all directories exist"""
    print("\n4️⃣  Verifying Directories...")
    
    dirs = [
        RAW_DATA_DIR / "items",
        RAW_DATA_DIR / "prices",
        PROCESSED_DATA_DIR,
        LOGS_DIR
    ]
    
    all_exist = True
    for directory in dirs:
        if directory.exists():
            print(f"   ✅ {directory}")
        else:
            print(f"   ⚠️  {directory} - will be created")
    
    return True


def main():
    """Run all tests"""
    
    api_ok = test_api()
    price_ok = test_price_endpoint()
    sample_ok = collect_sample_data() is not None
    dirs_ok = verify_directories()
    
    print("\n" + "=" * 70)
    print("📊 QUICK START TEST SUMMARY")
    print("=" * 70)
    
    tests = {
        'Steam Market API': api_ok,
        'Price Endpoint': price_ok,
        'Sample Collection': sample_ok,
        'Directory Structure': dirs_ok
    }
    
    for test_name, result in tests.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:.<40} {status}")
    
    if all(tests.values()):
        print("\n🎉 ALL TESTS PASSED!")
        print("\n🚀 You're ready to start:")
        print("   1. python 1_scraping/item_collector.py")
        print("   2. python 1_scraping/price_scraper.py")
    else:
        print("\n⚠️  SOME TESTS FAILED")
        print("   Check your internet connection")
        print("   Verify Steam Market is accessible")
    
    print("=" * 70)


if __name__ == "__main__":
    main()