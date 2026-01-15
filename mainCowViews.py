import os
import sys
import re
import math
import requests
import pandas as pd
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# Import Modules
sys.path.append(os.getcwd())
from modules.grid_scout import GridScout
from modules.deep_analyst import DeepAnalyst 

# Base Output Directory
BASE_OUTPUT_DIR = "output"
os.makedirs(BASE_OUTPUT_DIR, exist_ok=True)

def get_coordinates(city_name):
    print(f"[*] Geocoding target: {city_name}...")
    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {'q': city_name, 'format': 'json', 'limit': 1}
        headers = {'User-Agent': 'Praxis-Lead-Gen/1.0'}
        response = requests.get(url, params=params, headers=headers).json()
        if response:
            return float(response[0]['lat']), float(response[0]['lon'])
    except:
        pass
    print(f"   [!] Could not find city. Defaulting to Austin.")
    return 30.2672, -97.7431

def get_bounding_box(lat, lon, radius_km):
    lat_change = radius_km / 111.0
    lon_change = radius_km / (111.0 * math.cos(math.radians(lat)))
    return {
        'lat_min': lat - lat_change, 'lat_max': lat + lat_change,
        'long_min': lon - lon_change, 'long_max': lon + lon_change
    }

def clean_filename(name):
    """Removes illegal characters for folder names"""
    return re.sub(r'[\\/*?:"<>|]', "", name).replace(" ", "_")

def run_pipeline(keyword, city, radius_km):
    print(f"\n[PRAXIS ENGINE] Initializing Dragnet: {keyword} in {city}")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    
    # SETUP DRIVER
    print("[*] Spooling up Chrome Driver...")
    chrome_options = Options()
    chrome_options.add_argument("--log-level=3")
    # chrome_options.add_argument("--headless") 
    driver = webdriver.Chrome(options=chrome_options)
    
    try:
        # --- STAGE 1: DISCOVERY ---
        print("\n[1/3] GRID SCOUT (Discovery)...")
        scout = GridScout(driver)
        
        start_lat, start_lon = get_coordinates(city)
        city_bounds = get_bounding_box(start_lat, start_lon, radius_km)
        
        scout.execute_grid_pattern(city_bounds, keyword)
        
        candidates = scout.results
        print(f"[*] Total Candidates Found: {len(candidates)}")
        
        # --- STAGE 2: FILTERING ---
        print("\n[2/3] STATISTICAL FILTERING (2.5 - 4.6 Stars)...")
        
        df = pd.DataFrame(candidates)
        if df.empty:
            print("[!] No data found.")
            return

        df['rating'] = pd.to_numeric(df['rating'], errors='coerce').fillna(0)
        
        # Filter: Business Avg must be decent (2.5-4.6), so they have money/clients
        filtered_df = df[ (df['rating'] >= 2.5) & (df['rating'] <= 4.6) ]
        filtered_df = filtered_df.drop_duplicates(subset=['url'])
        
        targets = filtered_df.to_dict('records')
        print(f"[*] Filtered down to {len(targets)} viable targets.")

        if not targets:
            print("[!] No targets in the rating range.")
            return

        # --- STAGE 3: DEEP ANALYSIS (Visual Evidence Hunt) ---
        print("\n[3/3] DEEP ANALYST (Visual Evidence Hunt)...")
        analyst = DeepAnalyst(driver)
        
        final_dataset = []

        # Create City Folder
        safe_city = clean_filename(city)
        city_path = os.path.join(BASE_OUTPUT_DIR, safe_city)
        os.makedirs(city_path, exist_ok=True)

        for i, target in enumerate(targets): 
            print(f"   [{i+1}/{len(targets)}] Analyzing: {target['title']} ({target['rating']}*)")
            
            # Create Business Folder Name
            safe_business_name = clean_filename(target['title'])
            business_folder = os.path.join(city_path, safe_business_name)
            
            # Pass the SPECIFIC folder to the analyst
            analysis_result = analyst.analyze_candidate(target['url'], business_folder)
            
            if analysis_result and analysis_result['valid']:
                print(f"      [+] TARGET LOCKED. Evidence saved to {business_folder}")
                target.update(analysis_result)
                del target['valid']
                final_dataset.append(target)
            else:
                print("      [-] Skipped (No 1-2 star reviews with photos found).")
                # Optional: Remove empty business folder if we created it prematurely
                if os.path.exists(business_folder) and not os.listdir(business_folder):
                    os.rmdir(business_folder)

        # --- EXPORT ---
        if final_dataset:
            final_df = pd.DataFrame(final_dataset)
            csv_path = os.path.join(city_path, f"MASTER_LIST_{timestamp}.csv")
            final_df.to_csv(csv_path, index=False)
            
            print("\n" + "="*50)
            print(f"DONE. Generated {len(final_dataset)} leads.")
            print(f"Master CSV: {csv_path}")
            print(f"Evidence Structure: {city_path}/[Business_Name]/evidence.png")
            print("="*50)
        else:
            print("\n[!] No leads passed the Visual Evidence stage.")

    finally:
        print("\n[*] Closing Driver...")
        driver.quit()

if __name__ == "__main__":
    kw = input("Enter Keyword (e.g. Plumber): ") or "Plumber"
    city = input("Enter City (e.g. Raleigh): ") or "Raleigh"
    run_pipeline(kw, city, 3)