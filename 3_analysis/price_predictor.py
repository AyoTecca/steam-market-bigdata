"""
Price Prediction Model
Uses ML to predict item prices based on features
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import LabelEncoder
import pickle
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent))

try:
    from config import *
except ImportError:
    print("⚠️  Run from project root")
    sys.exit(1)


def load_and_prepare_data():
    """Load and prepare data for ML"""
    print("📥 Loading data...")
    
    parquet_path = PROCESSED_DATA_DIR / "market_data_full.parquet"
    df = pd.read_parquet(parquet_path)
    
    # Filter to items with prices
    df = df[df['lowest_price'] > 0].copy()
    print(f"✅ Loaded {len(df):,} items with prices")
    
    return df


def engineer_features(df):
    """Create features for ML model"""
    print("\n⚡ Engineering features...")
    
    # Encode categorical variables
    le_game = LabelEncoder()
    df['game_encoded'] = le_game.fit_transform(df['game_name'])
    
    # Encode rarity if exists
    if 'rarity' in df.columns:
        le_rarity = LabelEncoder()
        df['rarity_encoded'] = le_rarity.fit_transform(df['rarity'].fillna('Unknown'))
    
    # Log transform of price (target variable)
    df['log_price'] = np.log1p(df['lowest_price'])
    
    # Create derived features
    df['supply_demand_ratio'] = df['sell_listings'] / (df['volume'] + 1)
    df['listing_per_dollar'] = df['sell_listings'] / (df['lowest_price'] + 1)
    df['volume_per_listing'] = df['volume'] / (df['sell_listings'] + 1)
    
    # Fill NaN values
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    df[numeric_cols] = df[numeric_cols].fillna(0)
    
    print("✅ Features engineered")
    
    return df, le_game


def build_models(X_train, X_test, y_train, y_test):
    """Build and evaluate multiple ML models"""
    print("\n🤖 Building ML models...")
    
    models = {
        'Linear Regression': LinearRegression(),
        'Random Forest': RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1),
        'Gradient Boosting': GradientBoostingRegressor(n_estimators=100, max_depth=5, random_state=42)
    }
    
    results = {}
    
    for name, model in models.items():
        print(f"\n   Training {name}...")
        
        # Train
        model.fit(X_train, y_train)
        
        # Predict
        y_pred = model.predict(X_test)
        
        # Evaluate
        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)
        
        results[name] = {
            'model': model,
            'mae': mae,
            'rmse': rmse,
            'r2': r2,
            'predictions': y_pred
        }
        
        print(f"      MAE: {mae:.4f}")
        print(f"      RMSE: {rmse:.4f}")
        print(f"      R²: {r2:.4f}")
    
    return results


def feature_importance_analysis(model, feature_names):
    """Analyze feature importance"""
    print("\n📊 Feature Importance:")
    
    if hasattr(model, 'feature_importances_'):
        importances = model.feature_importances_
        indices = np.argsort(importances)[::-1]
        
        print("\n   Top 15 Most Important Features:")
        for i, idx in enumerate(indices[:15], 1):
            print(f"   {i:2d}. {feature_names[idx]:.<30} {importances[idx]:.4f}")
    else:
        print("   Model doesn't support feature importance")


def predict_new_item(model, le_game, sample_features):
    """Predict price for a new item"""
    print("\n🔮 Example Prediction:")
    
    # Example: CS:GO item with high volume, medium listings
    example = pd.DataFrame([{
        'game_encoded': 0,  # CS:GO
        'volume': 500,
        'sell_listings': 1000,
        'supply_demand_ratio': 2.0,
        'listing_per_dollar': 100,
        'volume_per_listing': 0.5,
        'rarity_encoded': 3
    }])
    
    # Ensure same features as training
    for col in sample_features:
        if col not in example.columns:
            example[col] = 0
    
    example = example[sample_features]
    
    predicted_log_price = model.predict(example)[0]
    predicted_price = np.expm1(predicted_log_price)
    
    print(f"   Input: CS:GO item, 500 volume, 1000 listings")
    print(f"   Predicted Price: ${predicted_price:.2f}")


def save_model(model, feature_names, le_game):
    """Save trained model"""
    model_data = {
        'model': model,
        'feature_names': feature_names,
        'label_encoder_game': le_game
    }
    
    model_path = PROCESSED_DATA_DIR / "price_prediction_model.pkl"
    with open(model_path, 'wb') as f:
        pickle.dump(model_data, f)
    
    print(f"\n💾 Model saved to: {model_path}")


def main():
    """Main execution"""
    print("=" * 70)
    print("🤖 STEAM MARKET - PRICE PREDICTION MODEL")
    print("=" * 70)
    
    # Load data
    df = load_and_prepare_data()
    
    # Engineer features
    df, le_game = engineer_features(df)
    
    # Select features for model
    feature_cols = [
        'game_encoded',
        'volume',
        'sell_listings',
        'supply_demand_ratio',
        'listing_per_dollar',
        'volume_per_listing'
    ]
    
    # Add rarity if exists
    if 'rarity_encoded' in df.columns:
        feature_cols.append('rarity_encoded')
    
    # Prepare data
    X = df[feature_cols]
    y = df['log_price']  # Predict log price
    
    print(f"\n📊 Dataset for ML:")
    print(f"   Features: {len(feature_cols)}")
    print(f"   Samples: {len(X):,}")
    print(f"   Target: log(price)")
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    
    print(f"\n   Training set: {len(X_train):,}")
    print(f"   Test set: {len(X_test):,}")
    
    # Build models
    results = build_models(X_train, X_test, y_train, y_test)
    
    # Find best model
    best_model_name = max(results, key=lambda k: results[k]['r2'])
    best_model = results[best_model_name]['model']
    
    print(f"\n🏆 Best Model: {best_model_name}")
    print(f"   R² Score: {results[best_model_name]['r2']:.4f}")
    
    # Feature importance
    feature_importance_analysis(best_model, feature_cols)
    
    # Example prediction
    predict_new_item(best_model, le_game, feature_cols)
    
    # Save model
    save_model(best_model, feature_cols, le_game)
    
    # Summary
    print("\n" + "=" * 70)
    print("✅ MODEL TRAINING COMPLETE!")
    print("=" * 70)
    print("\n📊 Results Summary:")
    for name, result in results.items():
        print(f"\n   {name}:")
        print(f"      MAE: {result['mae']:.4f}")
        print(f"      RMSE: {result['rmse']:.4f}")
        print(f"      R²: {result['r2']:.4f}")
    
    print("\n💡 Use this model to:")
    print("   • Predict prices for new items")
    print("   • Identify undervalued items")
    print("   • Understand price drivers")
    print("=" * 70)


if __name__ == "__main__":
    main()
