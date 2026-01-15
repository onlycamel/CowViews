import time
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class GridScout:
    def __init__(self, driver):
        self.driver = driver
        self.results = []
        self.MAX_DEPTH = 3 
        self.SATURATION_THRESHOLD = 15
        self.current_keyword = "business" 

    def scan_sector(self, lat_min, lat_max, long_min, long_max, depth=1):
        # 1. Navigate
        center_lat = (lat_min + lat_max) / 2
        center_long = (long_min + long_max) / 2
        
        # Inject keyword into URL
        url = f"https://www.google.com/maps/search/{self.current_keyword}/@{center_lat},{center_long},15z"
        
        print(f"   [>] Scanning Sector | Depth: {depth} | Center: {center_lat:.4f}, {center_long:.4f}")
        self.driver.get(url)
        
        # 2. Wait for load
        try:
            WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div[role='feed']"))
            )
        except:
            print("      [!] No feed detected (Empty sector).")
            return

        # 3. Extract
        current_haul = self._extract_listings_from_sidebar() 
        count = len(current_haul)
        print(f"      [+] Signal Strength: {count} listings detected.")

        # 4. DECISION: Harvest or Drill Deeper?
        if count >= self.SATURATION_THRESHOLD and depth < self.MAX_DEPTH:
            print(f"      [!] Sector Saturated. Initiating Fission Sequence...")
            mid_lat = (lat_min + lat_max) / 2
            mid_long = (long_min + long_max) / 2
            
            self.scan_sector(lat_min, mid_lat, long_min, mid_long, depth + 1)
            self.scan_sector(lat_min, mid_lat, mid_long, long_max, depth + 1)
            self.scan_sector(mid_lat, lat_max, long_min, mid_long, depth + 1)
            self.scan_sector(mid_lat, lat_max, mid_long, long_max, depth + 1)
        else:
            print(f"      [*] Sector Clear. Harvesting {count} targets.")
            self.results.extend(current_haul)

    def _extract_listings_from_sidebar(self):
        """
        Robustly extracts listings using semantic selectors (aria-labels) 
        instead of brittle class names.
        """
        scraped_items = []
        try:
            sidebar = self.driver.find_element(By.CSS_SELECTOR, "div[role='feed']")
            
            # Scroll to trigger lazy loading
            for _ in range(3):
                self.driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", sidebar)
                time.sleep(1.0)

            # Find all generic containers that look like a listing
            # (We look for the main anchor tag, then go up to its parent)
            elements = self.driver.find_elements(By.CSS_SELECTOR, "a[href^='https://www.google.com/maps/place']")
            
            for el in elements:
                url = el.get_attribute("href")
                title = el.get_attribute("aria-label")
                rating = 0.0
                
                if not title:
                    continue

                # --- ROBUST RATING STRATEGY ---
                try:
                    # Strategy 1: Look for the star icon's aria-label (e.g., "4.2 stars")
                    # We look in the PARENT container of the link to find the sibling span
                    parent = el.find_element(By.XPATH, "./..") 
                    
                    # Search deeply in the parent for any element with "stars" in the label
                    star_elem = parent.find_element(By.CSS_SELECTOR, "span[aria-label*='stars']")
                    star_text = star_elem.get_attribute("aria-label") 
                    
                    # regex to grab the first float number
                    match = re.search(r"(\d+(\.\d+)?)", star_text)
                    if match:
                        rating = float(match.group(1))
                        
                except:
                    # Strategy 2: Fallback to the text content (looking for "4.2")
                    try:
                        full_text = el.text
                        # Look for a pattern like "4.2 (" or "4.2 stars"
                        match = re.search(r"(\d\.\d)", full_text)
                        if match:
                            rating = float(match.group(1))
                    except:
                        pass # Give up, it stays 0.0

                if url and title:
                    scraped_items.append({
                        "url": url,
                        "title": title,
                        "rating": rating
                    })
                    
        except Exception as e:
            # print(f"Scrape Error: {e}") 
            pass

        return scraped_items

    def execute_grid_pattern(self, city_bounds, keyword):
        self.current_keyword = keyword 
        self.results = []
        self.scan_sector(
            city_bounds['lat_min'], 
            city_bounds['lat_max'], 
            city_bounds['long_min'], 
            city_bounds['long_max']
        )