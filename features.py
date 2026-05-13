import pandas as pd
import numpy as np

def create_features(df):
    """
    Creates features for food prediction:
    - Date-based features (DayOfWeek, Month, IsWeekend)
    - Categorical encoding (HostelID, MealType, EventType)
    - Lag features (t-1, t-2, t-7)
    - Rolling averages (3-day, 7-day)
    """
    df = df.sort_values(['HostelID', 'MealType', 'Date']).reset_index(drop=True)
    
    # 1. Date Features
    df['DayOfWeek'] = df['Date'].dt.dayofweek
    df['IsWeekend'] = df['DayOfWeek'].apply(lambda x: 1 if x >= 5 else 0)
    
    # 2. Lag Features (previous day same meal)
    # We group by HostelID and MealType to ensure lags are for the same context
    for col in ['ActualVeg', 'ActualNonVeg']:
        df[f'{col}_Lag1'] = df.groupby(['HostelID', 'MealType'])[col].shift(1)
        df[f'{col}_Lag2'] = df.groupby(['HostelID', 'MealType'])[col].shift(2)
        df[f'{col}_Lag7'] = df.groupby(['HostelID', 'MealType'])[col].shift(7)
        
    # 3. Rolling Mean Features (3-day and 7-day windows)
    for col in ['ActualVeg', 'ActualNonVeg']:
        df[f'{col}_Rolling3'] = df.groupby(['HostelID', 'MealType'])[col].shift(1).rolling(window=3).mean()
        df[f'{col}_Rolling7'] = df.groupby(['HostelID', 'MealType'])[col].shift(1).rolling(window=7).mean()
        
    # 4. Drop rows with NaN (due to lags/rolling)
    df = df.dropna().reset_index(drop=True)
    
    # 5. One-Hot Encoding for categorical variables
    categorical_cols = ['HostelID', 'MealType', 'EventType']
    df_encoded = pd.get_dummies(df, columns=categorical_cols)
    
    return df_encoded, categorical_cols

def prepare_prediction_features(df_historical, current_date, hostel_id, meal_type, event_type, expected_features):
    """
    Prepares features for a single prediction point.
    If historical context available, uses lag/rolling calculations.
    Otherwise, creates default features to allow prediction with trained models.
    """
    # Create a new row for the prediction point
    new_row = {
        'Date': pd.to_datetime(current_date),
        'HostelID': hostel_id,
        'MealType': meal_type,
        'EventType': event_type,
        'ActualVeg': 0, # Placeholder
        'ActualNonVeg': 0 # Placeholder
    }
    
    # Combine with enough historical data for the same hostel/meal context
    df_context = df_historical[
        (df_historical['HostelID'] == hostel_id) & 
        (df_historical['MealType'] == meal_type)
    ].tail(14) # Take last 14 days of this specific context
    
    df_combined = pd.concat([df_context, pd.DataFrame([new_row])], ignore_index=True)
    
    # Run the feature creation
    df_features, _ = create_features(df_combined)
    
    # If no features (no historical data), create default features
    if df_features.empty:
        X_pred = _create_default_features(hostel_id, meal_type, event_type, expected_features)
    else:
        # Get the last row (our prediction target)
        df_pred_point = df_features.tail(1)
        
        # Drop targets and Date
        X_pred = df_pred_point.drop(['Date', 'ActualVeg', 'ActualNonVeg'], axis=1)
    
    # Align with expected features from training
    for col in expected_features:
        if col not in X_pred.columns:
            X_pred[col] = 0
            
    return X_pred[expected_features]


def _create_default_features(hostel_id, meal_type, event_type, expected_features):
    """
    Creates default features when no historical data is available.
    Uses reasonable defaults for temporal features, allowing predictions
    even when a hostel has just been added to the system.
    """
    # Create a feature row with all zeros/defaults
    feature_dict = {}
    for col in expected_features:
        feature_dict[col] = 0
    
    # Set date-based features
    day_of_week = pd.Timestamp.today().dayofweek
    feature_dict['DayOfWeek'] = day_of_week
    feature_dict['IsWeekend'] = 1 if day_of_week >= 5 else 0
    
    # Set one-hot encoded categorical columns (set matching values to 1)
    for col in expected_features:
        if col.startswith('HostelID_'):
            if col == f'HostelID_{hostel_id}':
                feature_dict[col] = 1
        elif col.startswith('MealType_'):
            if col == f'MealType_{meal_type}':
                feature_dict[col] = 1
        elif col.startswith('EventType_'):
            if col == f'EventType_{event_type}':
                feature_dict[col] = 1
    
    return pd.DataFrame([feature_dict])[expected_features]
