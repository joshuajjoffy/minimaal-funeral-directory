import sqlite3
import pandas as pd

# ==========================================
# ⚙️ CONFIGURATION
# ==========================================
DB_FILE = "minimaal_homes_clean.db" # Ensure this matches your active DB

# ==========================================
# 🗺️ ZIP PREFIX DICTIONARY
# ==========================================
# Logic: Map the FIRST 2 DIGITS of a zip code to a State.
# This covers 99% of cases correctly for a directory app.
ZIP_MAP = {
    # Northeast
    '01': 'MA', '02': 'MA', '03': 'NH', '04': 'ME', '05': 'VT', '06': 'CT', '07': 'NJ', '08': 'NJ', '09': 'NY',
    '10': 'NY', '11': 'NY', '12': 'NY', '13': 'NY', '14': 'NY', '15': 'PA', '16': 'PA', '17': 'PA', '18': 'PA', '19': 'PA',
    # Mid-Atlantic / South
    '20': 'DC', '21': 'MD', '22': 'VA', '23': 'VA', '24': 'VA', '25': 'WV', '26': 'WV', '27': 'NC', '28': 'NC', '29': 'SC',
    '30': 'GA', '31': 'GA', '32': 'FL', '33': 'FL', '34': 'FL', '35': 'AL', '36': 'AL', '37': 'TN', '38': 'TN', '39': 'MS',
    # Midwest
    '40': 'KY', '41': 'KY', '42': 'KY', '43': 'OH', '44': 'OH', '45': 'OH', '46': 'IN', '47': 'IN', '48': 'MI', '49': 'MI',
    '50': 'IA', '51': 'IA', '52': 'IA', '53': 'WI', '54': 'WI', '55': 'MN', '56': 'MN', '57': 'SD', '58': 'ND', '59': 'MT',
    '60': 'IL', '61': 'IL', '62': 'IL', '63': 'MO', '64': 'MO', '65': 'MO', '66': 'KS', '67': 'KS', '68': 'NE', '69': 'NE',
    # South / Southwest
    '70': 'LA', '71': 'LA', '72': 'AR', '73': 'OK', '74': 'OK', '75': 'TX', '76': 'TX', '77': 'TX', '78': 'TX', '79': 'TX',
    '80': 'CO', '81': 'CO', '82': 'WY', '83': 'ID', '84': 'UT', '85': 'AZ', '86': 'AZ', '87': 'NM', '88': 'NM', '89': 'NV',
    # West
    '90': 'CA', '91': 'CA', '92': 'CA', '93': 'CA', '94': 'CA', '95': 'CA', '96': 'CA', '97': 'OR', '98': 'WA', '99': 'WA'
}

# ==========================================
# 🚀 STATE ENRICHMENT LOGIC
# ==========================================

def get_state_from_zip(zip_code):
    """Returns 'TX' if zip starts with '75', etc."""
    if not zip_code: return None
    
    clean_zip = str(zip_code).strip()
    
    if len(clean_zip) < 2: return None
    
    # Check first 2 digits
    prefix = clean_zip[:2]
    return ZIP_MAP.get(prefix)

def run_fast_state_fix():
    print(f"--- Filling Missing States (Fast Mode) ---")
    
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql_query("SELECT * FROM funeral_homes", conn)
    
    # Filter for rows that need fixing
    mask = (
        (df['state'].isna() | (df['state'] == "") | (df['state'] == "Unknown")) & 
        (df['zip_code'].notna() & (df['zip_code'] != ""))
    )
    
    rows_to_fix = df[mask]
    print(f"🧐 Found {len(rows_to_fix)} rows to fix.")

    if len(rows_to_fix) == 0:
        print("✅ No missing states found!")
        return

    fixed_count = 0

    for index, row in rows_to_fix.iterrows():
        new_state = get_state_from_zip(row['zip_code'])
        
        if new_state:
            df.at[index, 'state'] = new_state
            fixed_count += 1

    if fixed_count > 0:
        print(f"💾 Saving {fixed_count} recovered states...")
        df.to_sql('funeral_homes', conn, if_exists='replace', index=False)
        print("✅ Database updated successfully.")
    else:
        print("⚠️ No matching states found.")
    
    conn.close()

if __name__ == "__main__":
    run_fast_state_fix()