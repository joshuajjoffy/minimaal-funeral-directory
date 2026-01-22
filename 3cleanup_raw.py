import sqlite3
import pandas as pd
from thefuzz import fuzz

# ==========================================
# ⚙️ CONFIGURATION
# ==========================================
INPUT_DB = "raw_minimaal_homes.db"
OUTPUT_DB = "minimaal_homes_clean.db" # Saving to a new file to be safe
SIMILARITY_THRESHOLD = 60

# ==========================================
# 🛠️ LOGIC
# ==========================================

def has_website(value):
    """Checks if the website field is not empty/null."""
    if pd.isna(value) or value == "" or str(value).lower() == "none":
        return False
    return True

def run_cleanup():
    print(f"--- Opening {INPUT_DB} ---")
    
    conn = sqlite3.connect(INPUT_DB)
    try:
        # Load data
        df = pd.read_sql_query("SELECT * FROM funeral_homes", conn)
    except Exception as e:
        print(f"❌ Error reading DB: {e}")
        return
    conn.close()

    print(f"✅ Loaded {len(df)} rows. Starting 60% Similarity Scan...")

    # Sort by name to make the loop faster (compares neighbors)
    # This assumes duplicates are somewhat alphabetical (e.g., "Smith Inc" vs "Smith LLC")
    df = df.sort_values(by='name')
    records = df.to_dict('records')
    
    kept_records = []
    
    # We prime the list with the first record
    if records:
        kept_records.append(records[0])

    duplicates_removed_count = 0

    for i in range(1, len(records)):
        candidate = records[i]
        last_kept = kept_records[-1]

        # 1. Check Name Similarity
        # We assume 'name' column exists based on your previous messages
        score = fuzz.ratio(str(candidate['name']).lower(), str(last_kept['name']).lower())

        if score > SIMILARITY_THRESHOLD:
            # 🚨 DUPLICATE DETECTED (>60% Match)
            
            # 2. Apply "Website Rule"
            # Logic: If one has a website and the other doesn't, KEEP the one with the website.
            
            last_has_site = has_website(last_kept.get('detail_url'))
            curr_has_site = has_website(candidate.get('detail_url'))

            if last_has_site and not curr_has_site:
                # Keep 'last_kept' (it has the site). Ignore 'candidate'.
                duplicates_removed_count += 1
                continue 

            elif curr_has_site and not last_has_site:
                # 'candidate' is better! Replace 'last_kept' with 'candidate'.
                kept_records.pop() # Remove the weaker one
                kept_records.append(candidate) # Add the stronger one
                duplicates_removed_count += 1
                continue
            
            # If both have websites (or neither), we usually consider them duplicates anyway.
            # Default behavior: Keep the first one found (last_kept) and drop candidate.
            duplicates_removed_count += 1
            
        else:
            # Not a duplicate, add to list
            kept_records.append(candidate)

    # ==========================================
    # 💾 SAVE
    # ==========================================
    print(f"🧹 Removed {duplicates_removed_count} duplicates.")
    print(f"📉 Final count: {len(kept_records)} unique homes.")

    clean_df = pd.DataFrame(kept_records)
    
    # Save to NEW clean database
    conn_out = sqlite3.connect(OUTPUT_DB)
    clean_df.to_sql('funeral_homes', conn_out, if_exists='replace', index=False)
    conn_out.close()
    print(f"✅ Saved clean data to {OUTPUT_DB}")

if __name__ == "__main__":
    run_cleanup()