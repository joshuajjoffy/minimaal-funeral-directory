import sqlite3
import pandas as pd
import ast # Library to safely parse stringified python dicts
import re  # Regex library

# ==========================================
# ⚙️ CONFIGURATION
# ==========================================
DB_FILE = "minimaal_homes_clean.db" # Make sure this matches your current active DB

# ==========================================
# 🛠️ ZIP EXTRACTION LOGIC
# ==========================================

def extract_zip_from_address(address_str):
    """
    Analyzes the address string to find a 5-digit Zip Code.
    Handles both 'Dict-like strings' and 'Comma-separated strings'.
    """
    if not isinstance(address_str, str) or not address_str.strip():
        return None

    address_str = address_str.strip()

    # --- CASE 1: It looks like a Dictionary (starts with {) ---
    if address_str.startswith("{") and "postalCode" in address_str:
        try:
            # We use ast.literal_eval because standard json.loads fails on single quotes ' '
            address_dict = ast.literal_eval(address_str)
            
            # Extract the postal code
            raw_zip = address_dict.get('postalCode')
            
            # Clean it (sometimes it might be int, sometimes str)
            if raw_zip:
                # regex to grab just the first 5 digits
                match = re.search(r'\b\d{5}\b', str(raw_zip))
                if match:
                    return match.group(0)
        except:
            pass # If parsing fails, fall through to text method

    # --- CASE 2: Standard Text String ---
    # User Logic: "First 5 numbers from 2nd last comma"
    # Better Engineering Logic: "Find the 5-digit number specifically"
    
    # Regex: Look for exactly 5 digits.
    # \b means "word boundary" so we don't catch the middle of a phone number.
    # We look for the LAST occurrence of a zip code in the string, 
    # because typically zip is at the end.
    matches = re.findall(r'\b\d{5}\b', address_str)
    
    if matches:
        # Return the last one found (usually the Zip Code in an address string)
        return matches[-1]

    return None

# ==========================================
# 🚀 EXECUTION
# ==========================================

def run_zip_fix():
    print(f"--- Fixing Missing Zip Codes in {DB_FILE} ---")
    
    conn = sqlite3.connect(DB_FILE)
    
    # 1. Load Data
    df = pd.read_sql_query("SELECT * FROM funeral_homes", conn)
    
    # Check how many missing before
    missing_before = df['zip_code'].isna() | (df['zip_code'] == "")
    print(f"🧐 Found {missing_before.sum()} rows with missing Zip Codes.")

    fixed_count = 0

    # 2. Iterate and Fix
    for index, row in df.iterrows():
        # Only fix if zip is missing or empty
        current_zip = row.get('zip_code')
        
        if pd.isna(current_zip) or current_zip == "" or current_zip == "None":
            address = row.get('address')
            
            new_zip = extract_zip_from_address(address)
            
            if new_zip:
                # Update the DataFrame
                df.at[index, 'zip_code'] = new_zip
                fixed_count += 1
                
                # Optional: Print first 5 fixes to verify logic
                if fixed_count <= 5:
                    print(f"   ✅ Fixed: '{address[:30]}...' -> {new_zip}")

    # 3. Save back to DB
    if fixed_count > 0:
        print(f"💾 Saving {fixed_count} recovered zip codes...")
        df.to_sql('funeral_homes', conn, if_exists='replace', index=False)
        print("✅ Database updated successfully.")
    else:
        print("⚠️ No zip codes could be recovered.")
    
    conn.close()

if __name__ == "__main__":
    run_zip_fix()