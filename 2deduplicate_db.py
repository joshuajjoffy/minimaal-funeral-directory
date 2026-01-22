import sqlite3
import pandas as pd
import numpy as np

# ==========================================
# ⚙️ CONFIGURATION
# ==========================================
DB_FILE = "raw_minimaal_homes.db"

# ==========================================
# 🛠️ SMART MERGE FUNCTION
# ==========================================

def smart_deduplicate(df, subset_col):
    """
    Groups data by a specific column (e.g., 'detail_url').
    Merges rows so we keep the first non-null value for every field.
    """
    print(f"   ...Grouping by '{subset_col}'")
    
    # 1. Separate rows that have this value vs rows that don't (Null/Empty)
    # We only want to deduplicate rows where the key exists!
    mask_has_value = df[subset_col].notna() & (df[subset_col] != "")
    
    df_to_dedup = df[mask_has_value].copy()
    df_others = df[~mask_has_value].copy()
    
    # 2. The Magic: Groupby + First()
    # "first()" in Pandas automatically finds the first NON-NULL value in the group.
    # This effectively merges the data.
    df_deduped = df_to_dedup.groupby(subset_col, as_index=False).first()
    
    print(f"   ...Merged {len(df_to_dedup)} rows down to {len(df_deduped)}")
    
    # 3. Combine back with the rows we skipped (the ones with empty keys)
    return pd.concat([df_deduped, df_others], ignore_index=True)

# ==========================================
# 🚀 EXECUTION
# ==========================================

def run_deduplication():
    print("--- Starting Smart Deduplication ---")
    
    conn = sqlite3.connect(DB_FILE)
    
    # 1. Load Data
    try:
        df = pd.read_sql_query("SELECT * FROM funeral_homes", conn)
        print(f"✅ Loaded {len(df)} rows.")
    except Exception as e:
        print(f"❌ Error loading DB: {e}")
        return

    # 2. Pre-processing: Convert empty strings to NaN (so merge works)
    df.replace("", np.nan, inplace=True)
    df.replace("None", np.nan, inplace=True)
    
    # 3. Normalization (Crucial for Address matching)
    # We temporarily clean the address column to ensure '123 Main St' matches '123 main st'
    # We save the original address but use a temp column for grouping
    if 'address' in df.columns:
        df['address_clean'] = df['address'].astype(str).str.lower().str.strip().str.replace(r'[^\w\s]', '', regex=True)
    
    # ---------------------------------------------------------
    # PASS 1: Deduplicate by 'detail_url'
    # ---------------------------------------------------------
    if 'detail_url' in df.columns:
        print("🔹 Pass 1: Deduplicating by URL...")
        df = smart_deduplicate(df, 'detail_url')

    # ---------------------------------------------------------
    # PASS 2: Deduplicate by 'address'
    # ---------------------------------------------------------
    if 'address_clean' in df.columns:
        print("🔹 Pass 2: Deduplicating by Address...")
        df = smart_deduplicate(df, 'address_clean')
        
        # Remove the temp column
        df.drop(columns=['address_clean'], inplace=True)

    # 4. Save back to DB
    print("💾 Saving clean data...")
    df.to_sql('funeral_homes', conn, if_exists='replace', index=False)
    
    conn.close()
    print(f"✅ Done! Final count: {len(df)} rows.")

if __name__ == "__main__":
    run_deduplication()