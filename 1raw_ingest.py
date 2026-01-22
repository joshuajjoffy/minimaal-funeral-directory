import pandas as pd
import sqlite3
import json
import uuid
import datetime

# ==========================================
# ⚙️ CONFIGURATION
# ==========================================
# Make sure these filenames match exactly what you have in your folder
JSON_FILE_1 = "funeral_home_listings.json"  # e.g., 'source_a.json'
JSON_FILE_2 = "funeral_home_locations.json"  # e.g., 'source_b.json'
SQLITE_DB_SOURCE = "funeral_homes_legacy.db" # e.g., 'legacy.db'
OUTPUT_DB = "raw_minimaal_homes.db"   

# 🎯 THE TARGET SCHEMA
FINAL_COLUMNS = [
    'id', 'name', 'address', 'city', 'state', 'zip_code', 
    'country', 'price_range', 'rating', 'detail_url', 
    'image_url', 'listing_state', 'scraped_at'
]

# ==========================================
# 🛠️ HELPER FUNCTIONS
# ==========================================

def map_to_schema(df, source_name):
    """
    Maps a raw DataFrame to the strict target schema.
    Renames columns if they match loosely, otherwise fills with None.
    """
    clean_df = pd.DataFrame()
    
    # 1. Generate IDs if they don't exist
    if 'id' not in df.columns:
        clean_df['id'] = [str(uuid.uuid4()) for _ in range(len(df))]
    else:
        clean_df['id'] = df['id']

    # 2. Add Metadata
    clean_df['scraped_at'] = datetime.datetime.now().isoformat()
    clean_df['listing_state'] = 'active'

    # 3. Map columns
    column_mapping = {
        'name': ['name', 'title', ],
        'address': ['address'],
        'city': ['city', 'town'],
        'state': ['state', 'province', 'region'],
        'zip_code': [ 'zip_code', ],
        'country': ['country'],
        'price_range': ['price'],
        'rating': ['rating'],
        'detail_url': ['websiteUrl', 'website','detail_url'],
        'image_url': ['image', 'image_url']
    }

    for target_col, potential_names in column_mapping.items():
        clean_df[target_col] = None # Default to empty
        for raw_col in potential_names:
            if raw_col in df.columns:
                clean_df[target_col] = df[raw_col]
                break 

    # 4. Handle Country Default
    clean_df['country'] = clean_df['country'].fillna('USA')

    # 5. SANITIZATION STEP (The Fix!) 🚑
    # Converts any Dictionaries or Lists to Strings to prevent SQLite crash
    for col in FINAL_COLUMNS:
        if col in clean_df.columns:
            clean_df[col] = clean_df[col].apply(lambda x: str(x) if isinstance(x, (dict, list)) else x)

    return clean_df[FINAL_COLUMNS]

# ==========================================
# 🚀 EXECUTION
# ==========================================

def run_etl():
    print("--- Starting Strict Schema ETL (Fixed) ---")
    
    all_clean_data = []

    # 1. JSON 1
    try:
        with open(JSON_FILE_1, 'r') as f:
            data = json.load(f)
            # Handle if JSON is a dict with a key like 'data'
            if isinstance(data, dict):
                # Try to find the list inside
                keys = list(data.keys())
                if keys: data = data[keys[0]]
            
            df = pd.DataFrame(data)
            clean = map_to_schema(df, JSON_FILE_1)
            all_clean_data.append(clean)
            print(f"✅ Processed {len(clean)} rows from {JSON_FILE_1}")
    except Exception as e:
        print(f"❌ Error processing {JSON_FILE_1}: {e}")

    # 2. JSON 2
    try:
        with open(JSON_FILE_2, 'r') as f:
            data = json.load(f)
            if isinstance(data, dict):
                 keys = list(data.keys())
                 if keys: data = data[keys[0]]
            
            df = pd.DataFrame(data)
            clean = map_to_schema(df, JSON_FILE_2)
            all_clean_data.append(clean)
            print(f"✅ Processed {len(clean)} rows from {JSON_FILE_2}")
    except Exception as e:
        print(f"❌ Error processing {JSON_FILE_2}: {e}")

    # 3. DB
    try:
        conn_src = sqlite3.connect(SQLITE_DB_SOURCE)
        cursor = conn_src.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        if tables:
            table_name = tables[0][0]
            df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn_src)
            clean = map_to_schema(df, SQLITE_DB_SOURCE)
            all_clean_data.append(clean)
            print(f"✅ Processed {len(clean)} rows from DB")
        conn_src.close()
    except Exception as e:
        print(f"❌ Error processing DB: {e}")

    # 4. Save
    if all_clean_data:
        final_df = pd.concat(all_clean_data, ignore_index=True)
        
        conn_out = sqlite3.connect(OUTPUT_DB)
        final_df.to_sql('funeral_homes', conn_out, if_exists='replace', index=False)
        conn_out.close()
        
        print(f"💾 Success! Saved {len(final_df)} rows to {OUTPUT_DB}")
    else:
        print("⚠️ No data was processed.")

if __name__ == "__main__":
    run_etl()