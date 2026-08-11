import pandas as pd
import requests
import re
import os

HEADERS = {"X-API-Key": "csdb-admin-key-2025"}
URL = "http://0.0.0.0:8001"

def dataframe_to_upload_format(df, table_name):
    """
    Convert a pandas DataFrame to the format required by the new upload API
    
    Args:
        df: pandas DataFrame
        table_name: string - name for the table
        
    Returns:
        dict: Format ready for API upload
    """
    return {
        "table_name": table_name,
        "columns": df.columns.tolist(),
        "rows": df.values.tolist()
    }


def clean_table_name(name):
    return re.sub(r'\W|^(?=\d)', '_', name)

def convert_file_to_sqlite(file_path, base_table_name=None, sheet=None, multi=False):
    # Use file name as prefix if base_table_name is not provided
    if base_table_name is None:
        base_table_name = os.path.splitext(os.path.basename(file_path))[0]

    if file_path.endswith('.xlsm') or file_path.endswith('.xlsx') or file_path.endswith('.xls'):
    
        excel = pd.ExcelFile(file_path, engine='openpyxl')

        if not multi:
            df = pd.read_excel(excel, sheet_name=sheet or 0)
            table_name = clean_table_name(f"{base_table_name}_{sheet or 0}")
            sql_table = dataframe_to_upload_format(df, table_name)
            print(f"✅ Wrote sheet '{sheet or 0}' to table '{table_name}'")
            return sql_table
        else:
            dict_of_tables = {}
            for sheet_name in excel.sheet_names:
                df = pd.read_excel(excel, sheet_name=sheet_name)
                table_name = clean_table_name(f"{base_table_name}_{sheet_name}")
                dict_of_tables[table_name] = dataframe_to_upload_format(df, table_name)
                print(f"✅ Wrote sheet '{sheet_name}' to table '{table_name}'")
            return dict_of_tables
    
    elif file_path.endswith('.csv'):
        df = pd.read_csv(file_path)
        table_name = clean_table_name(base_table_name or 'csv_data')
        sql_table = dataframe_to_upload_format(df, table_name)
        print(f"✅ Wrote CSV data to table '{table_name}'")
        return sql_table
        
    
    else:
        raise ValueError("Unsupported file format. Please provide a .xlsm, .xlsx, .xls, or .csv file.")
    
    
def post_file_to_sqlite(file_path, url, multi=False):
    """
    Post a file to the SQLite database via API.
    
    Args:
        file_path: Path to the file to be uploaded
        url: API endpoint URL
        multi: Whether to upload all sheets as separate tables
    """
    
    if not multi:
        table_to_upload = convert_file_to_sqlite(file_path, multi=multi)
        response = requests.post(url, json=table_to_upload, headers=HEADERS)
    else:
        tables_to_upload = convert_file_to_sqlite(file_path, multi=multi)
        for table_name, table_data in tables_to_upload.items():
            response = requests.post(url, json=table_data, headers=HEADERS)
            if response.status_code != 200:
                print(f"Error uploading table '{table_name}': {response.text}")
            else:
                print(f"✅ Successfully uploaded table '{table_name}'")
        