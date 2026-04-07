import pandas as pd
import numpy as np
import joblib
import features
import os

def predict_food(date, hostel_id, meal_type, event_type, csv_file='historical_meal_data.csv'):
    """
    Predicts food counts for a given date and hostel using its specific XGBoost models.
    """
    # 1. Load models dynamically for the specific hostel
    model_veg_path = f'models/model_{hostel_id}_veg.pkl'
    model_nonveg_path = f'models/model_{hostel_id}_nonveg.pkl'
    features_path = f'models/features_{hostel_id}.pkl'
    
    if not (os.path.exists(model_veg_path) and os.path.exists(model_nonveg_path)):
        return {"error": f"Models for hostel {hostel_id} not found. Train them first using model.py."}
    
    try:
        model_veg = joblib.load(model_veg_path)
        model_non_veg = joblib.load(model_nonveg_path)
        expected_features = joblib.load(features_path)
    except Exception as e:
        return {"error": f"Failed to load models for {hostel_id}: {str(e)}"}
    
    # 2. Prepare features for the prediction point
    df_historical = pd.read_csv(csv_file)
    df_historical['Date'] = pd.to_datetime(df_historical['Date'])
    
    # Filter historical data for THIS hostel to build relevant features
    df_hostel_hist = df_historical[df_historical['HostelID'] == hostel_id].copy()
    
    X_pred = features.prepare_prediction_features(
        df_hostel_hist, date, hostel_id, meal_type, event_type, expected_features
    )
    
    if X_pred.empty:
        return {"error": f"Not enough history for {hostel_id} to make a prediction."}
    
    # 3. Predict
    pred_veg = model_veg.predict(X_pred)[0]
    pred_non_veg = model_non_veg.predict(X_pred)[0]
    
    return {
        "Date": date,
        "HostelID": hostel_id,
        "MealType": meal_type,
        "EventType": event_type,
        "PredictedVeg": int(round(max(0, pred_veg))),
        "PredictedNonVeg": int(round(max(0, pred_non_veg)))
    }

if __name__ == "__main__":
    # Test prediction for different hostels
    test_date = "2026-04-12"
    
    print("\n--- Predictions for Hostel H1 ---")
    print(predict_food(test_date, 'H1', 'Lunch', 'None'))
    
    print("\n--- Predictions for Hostel H2 ---")
    print(predict_food(test_date, 'H2', 'Dinner', 'Special Menu'))
