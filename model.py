import pandas as pd
import numpy as np
import xgboost as xgb
import joblib
import os
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
import features

def _load_training_data(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.xlsx':
        return pd.read_excel(file_path, engine='openpyxl')
    elif ext == '.xls':
        return pd.read_excel(file_path, engine='xlrd')
    else:
        return pd.read_csv(file_path)


def train_all_hostels(csv_file='historical_meal_data.csv'):
    """
    Trains separate XGBoost models for each unique HostelID in the dataset.
    """
    try:
        df_raw = _load_training_data(csv_file)
    except Exception as e:
        raise RuntimeError(f"Failed to load training data from {csv_file}: {str(e)}")

    df_raw['Date'] = pd.to_datetime(df_raw['Date'])
    
    # Get all unique hostels
    hostels = df_raw['HostelID'].unique()
    print(f"Found {len(hostels)} hostels: {hostels}")
    
    if not os.path.exists('models'):
        os.makedirs('models')
    
    for hostel_id in hostels:
        print(f"\n--- Training Models for Hostel: {hostel_id} ---")
        
        # Filter data by HostelID
        df_hostel = df_raw[df_raw['HostelID'] == hostel_id].copy()
        
        # Feature Engineering (per hostel)
        df_encoded, _ = features.create_features(df_hostel)
        
        # Split features and targets
        X = df_encoded.drop(['Date', 'ActualVeg', 'ActualNonVeg'], axis=1)
        y_veg = df_encoded['ActualVeg']
        y_non_veg = df_encoded['ActualNonVeg']
        
        # Save feature names for consistency
        feature_names = X.columns.tolist()
        joblib.dump(feature_names, f'models/features_{hostel_id}.pkl')
        
        # Split Train/Test
        X_train, X_test, y_veg_train, y_veg_test = train_test_split(X, y_veg, test_size=0.2, random_state=42)
        _, _, y_non_veg_train, y_non_veg_test = train_test_split(X, y_non_veg, test_size=0.2, random_state=42)
        
        # Train Veg Model
        print(f"Training Veg model for {hostel_id}...")
        model_veg = xgb.XGBRegressor(n_estimators=100, max_depth=6, learning_rate=0.1)
        model_veg.fit(X_train, y_veg_train)
        
        # Train Non-Veg Model
        print(f"Training Non-Veg model for {hostel_id}...")
        model_non_veg = xgb.XGBRegressor(n_estimators=100, max_depth=6, learning_rate=0.1)
        model_non_veg.fit(X_train, y_non_veg_train)
        
        # Save per-hostel models
        joblib.dump(model_veg, f'models/model_{hostel_id}_veg.pkl')
        joblib.dump(model_non_veg, f'models/model_{hostel_id}_nonveg.pkl')
        print(f"Models saved for {hostel_id} in models/ folder.")

if __name__ == "__main__":
    train_all_hostels()
