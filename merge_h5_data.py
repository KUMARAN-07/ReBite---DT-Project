"""
Script to merge H5 hostel data from Excel into historical_meal_data.csv
"""
import pandas as pd
import os

def merge_h5_data(excel_file, csv_file='historical_meal_data.csv'):
    """
    Merges H5 data from Excel file into the historical meal data CSV.
    """
    # Read the Excel file
    try:
        df_h5 = pd.read_excel(excel_file)
        print(f"✓ Loaded H5 data from {excel_file}")
        print(f"  Shape: {df_h5.shape}")
        print(f"  Columns: {df_h5.columns.tolist()}\n")
    except FileNotFoundError:
        print(f"✗ Error: Excel file not found: {excel_file}")
        return False
    except Exception as e:
        print(f"✗ Error reading Excel file: {e}")
        return False
    
    # Read the existing CSV
    try:
        df_existing = pd.read_csv(csv_file)
        print(f"✓ Loaded existing CSV data from {csv_file}")
        print(f"  Shape: {df_existing.shape}")
        print(f"  Existing hostels: {df_existing['HostelID'].unique().tolist()}\n")
    except FileNotFoundError:
        print(f"✗ Error: CSV file not found: {csv_file}")
        return False
    except Exception as e:
        print(f"✗ Error reading CSV file: {e}")
        return False
    
    # Ensure columns match
    expected_cols = ['Date', 'HostelID', 'MealType', 'EventType', 'ActualVeg', 'ActualNonVeg']
    h5_cols_lower = [col.lower() for col in df_h5.columns]
    
    # Rename H5 columns to match if needed
    col_mapping = {}
    for expected_col in expected_cols:
        if expected_col.lower() not in h5_cols_lower:
            print(f"✗ Warning: Column '{expected_col}' not found in Excel data")
        else:
            # Find the exact column name in H5 data
            for col in df_h5.columns:
                if col.lower() == expected_col.lower():
                    if col != expected_col:
                        col_mapping[col] = expected_col
    
    if col_mapping:
        df_h5 = df_h5.rename(columns=col_mapping)
        print(f"✓ Renamed columns: {col_mapping}\n")
    
    # Ensure Date is datetime
    df_h5['Date'] = pd.to_datetime(df_h5['Date'])
    df_existing['Date'] = pd.to_datetime(df_existing['Date'])
    
    # Combine data
    df_combined = pd.concat([df_existing, df_h5[expected_cols]], ignore_index=True)
    
    # Remove duplicates (if any)
    df_combined = df_combined.drop_duplicates(subset=['Date', 'HostelID', 'MealType'], keep='first')
    
    # Sort by date
    df_combined = df_combined.sort_values(['HostelID', 'Date', 'MealType']).reset_index(drop=True)
    
    # Save back to CSV
    df_combined.to_csv(csv_file, index=False)
    print(f"✓ Saved merged data to {csv_file}")
    print(f"  New shape: {df_combined.shape}")
    print(f"  Hostels now: {df_combined['HostelID'].unique().tolist()}\n")
    
    # Show summary
    for hostel in df_combined['HostelID'].unique():
        count = len(df_combined[df_combined['HostelID'] == hostel])
        date_range = f"{df_combined[df_combined['HostelID'] == hostel]['Date'].min()} to {df_combined[df_combined['HostelID'] == hostel]['Date'].max()}"
        print(f"  {hostel}: {count} rows ({date_range})")
    
    return True

if __name__ == "__main__":
    # Save the uploaded file first - you need to save it as this filename
    excel_file = 'realistic_hostel_meal_data_2026 - H5 - Readable.xlsx'
    
    print("=" * 60)
    print("H5 Data Merge Script")
    print("=" * 60)
    print(f"\nLooking for: {excel_file}\n")
    
    if merge_h5_data(excel_file):
        print("\n✓ Successfully merged H5 data!")
        print("\nYou can now retrain the models:")
        print("  python model.py")
    else:
        print("\n✗ Merge failed. Please save the Excel file to the project directory first.")
