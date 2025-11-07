import sys
from pathlib import Path
import requests

def check_python():
    version = sys.version_info
    print(f"🐍 Python: {version.major}.{version.minor}.{version.micro}")
    if version.major == 3 and version.minor >= 8:
        print("   ✅ Version OK")
        return True
    else:
        print("   ❌ Need Python 3.8+")
        return False

def check_packages():
    required = ['requests', 'pandas', 'numpy', 'tqdm', 'beautifulsoup4']
    print("\n📦 Packages:")
    all_ok = True
    for pkg in required:
        try:
            __import__(pkg.replace('-', '_'))
            print(f"   ✅ {pkg}")
        except ImportError:
            print(f"   ❌ {pkg}")
            all_ok = False
    return all_ok

def check_directories():
    dirs = [
        'data/raw/items',
        'data/raw/prices',
        'data/raw/history',
        'data/processed',
        'notebooks',
        'logs'
    ]
    print("\n📁 Directories:")
    for d in dirs:
        path = Path(d)
        path.mkdir(parents=True, exist_ok=True)
        print(f"   ✅ {d}")
    return True

def check_internet():
    print("\n🌐 Internet:")
    try:
        r = requests.get('https://steamcommunity.com/market', timeout=5)
        if r.status_code == 200:
            print("   ✅ Steam Market accessible")
            return True
    except:
        print("   ❌ Cannot reach Steam")
        return False

def test_api():
    print("\n🎮 Steam API:")
    try:
        url = "https://steamcommunity.com/market/search/render/"
        params = {'appid': 730, 'count': 1, 'norender': 1}
        r = requests.get(url, params=params, timeout=10)
        if r.status_code == 200 and r.json().get('success'):
            print("   ✅ API working")
            return True
    except:
        pass
    print("   ❌ API test failed")
    return False

def main():
    print("=" * 70)
    print("🔍 STEAM MARKET PROJECT - SETUP CHECK")
    print("=" * 70)
    
    checks = {
        'Python': check_python(),
        'Packages': check_packages(),
        'Directories': check_directories(),
        'Internet': check_internet(),
        'Steam API': test_api()
    }
    
    print("\n" + "=" * 70)
    print("📊 SUMMARY")
    print("=" * 70)
    for name, result in checks.items():
        print(f"{name:.<30} {'✅ PASS' if result else '❌ FAIL'}")
    
    if all(checks.values()):
        print("\n🎉 ALL CHECKS PASSED!")
        print("\n🚀 Ready to start:")
        print("1. python 1_scraping/item_collector.py")
        print("2. python 1_scraping/price_scraper.py")
        print("3. python 2_processing/data_merger.py")
    else:
        print("\n⚠️  FIX ISSUES FIRST")
        print("Run: pip install -r requirements.txt")
    
    print("=" * 70)

if __name__ == "__main__":
    main()