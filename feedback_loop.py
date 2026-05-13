import pandas as pd
import numpy as np
import xgboost as xgb
import joblib
import features
import os
from sklearn.metrics import mean_absolute_error

class HostelFeedbackLoop:
    """
    Manages self-learning feedback loop for individual hostels.
    Each hostel has its own dataset partition and model.
    """
    def __init__(self, historical_csv='historical_meal_data.csv'):
        self.historical_csv = historical_csv
        if not os.path.exists('models'):
            os.makedirs('models')

    def record_actuals(self, date, hostel_id, meal_type, event_type, actual_veg, actual_nonveg):
        """
        Appends new consumption data for a specific hostel.
        """
        new_row = pd.DataFrame([{
            'Date': date,
            'HostelID': hostel_id,
            'MealType': meal_type,
            'EventType': event_type,
            'ActualVeg': actual_veg,
            'ActualNonVeg': actual_nonveg
        }])
        
        # Append to CSV
        new_row.to_csv(self.historical_csv, mode='a', header=not os.path.exists(self.historical_csv), index=False)
        print(f"Recorded data for {hostel_id} at {date}")

    def retrain_hostel(self, hostel_id, decay_rate=0.05):
        """
        Retrains only the models for the specified hostel.
        Uses recency-based sample weighting.
        """
        print(f"\n--- Retraining Models for {hostel_id} ---")
        
        df_all = pd.read_csv(self.historical_csv)
        df_all['Date'] = pd.to_datetime(df_all['Date'])
        
        # 1. Filter data for the specific hostel
        df_hostel = df_all[df_all['HostelID'] == hostel_id].copy()
        
        # 2. Feature Engineering (per hostel)
        df_encoded, _ = features.create_features(df_hostel)
        
        X = df_encoded.drop(['Date', 'ActualVeg', 'ActualNonVeg'], axis=1)
        y_veg = df_encoded['ActualVeg']
        y_nonveg = df_encoded['ActualNonVeg']
        
        # 3. Weighted Learning: More importance to recent records
        max_date = df_encoded['Date'].max()
        days_from_max = (max_date - df_encoded['Date']).dt.days
        weights = np.exp(-decay_rate * days_from_max)
        
        # Load previous models to measure pre-retrain error on current hostel data.
        old_veg_path = f'models/model_{hostel_id}_veg.pkl'
        old_nonveg_path = f'models/model_{hostel_id}_nonveg.pkl'
        pre_mae_veg = None
        pre_mae_nonveg = None
        if os.path.exists(old_veg_path) and os.path.exists(old_nonveg_path):
            old_model_veg = joblib.load(old_veg_path)
            old_model_nonveg = joblib.load(old_nonveg_path)
            pre_mae_veg = float(mean_absolute_error(y_veg, old_model_veg.predict(X)))
            pre_mae_nonveg = float(mean_absolute_error(y_nonveg, old_model_nonveg.predict(X)))

        # 4. Retrain Veg Model
        model_veg = xgb.XGBRegressor(n_estimators=100, max_depth=6, learning_rate=0.1)
        model_veg.fit(X, y_veg, sample_weight=weights)
        
        # 5. Retrain Non-Veg Model
        model_nonveg = xgb.XGBRegressor(n_estimators=100, max_depth=6, learning_rate=0.1)
        model_nonveg.fit(X, y_nonveg, sample_weight=weights)
        
        # 6. Save updated per-hostel models
        joblib.dump(model_veg, f'models/model_{hostel_id}_veg.pkl')
        joblib.dump(model_nonveg, f'models/model_{hostel_id}_nonveg.pkl')
        joblib.dump(X.columns.tolist(), f'models/features_{hostel_id}.pkl')
        
        print(f"Feedback Loop: {hostel_id} models updated based on latest data.")
        post_mae_veg = float(mean_absolute_error(y_veg, model_veg.predict(X)))
        post_mae_nonveg = float(mean_absolute_error(y_nonveg, model_nonveg.predict(X)))
        return {
            "pre_mae_veg": pre_mae_veg,
            "pre_mae_nonveg": pre_mae_nonveg,
            "post_mae_veg": post_mae_veg,
            "post_mae_nonveg": post_mae_nonveg
        }

if __name__ == "__main__":
    loop = HostelFeedbackLoop()
    
    # Example: H1 had a sudden spike in veg consumption
    loop.record_actuals('2026-04-06', 'H1', 'Lunch', 'None', 250, 200)
    
    # Retrain only H1's model
    loop.retrain_hostel('H1')
