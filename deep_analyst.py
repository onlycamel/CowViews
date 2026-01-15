import time
import os
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class DeepAnalyst:
    def __init__(self, driver):
        self.driver = driver

    def analyze_candidate(self, url, evidence_folder):
        """
        PROTOCOL: VISUAL PROOF
        1. Visits Listing -> Reviews Tab.
        2. Scrolls to load reviews.
        3. Scans for a review that matches:
           - Rating: 1 or 2 Stars
           - Content: MUST have an image attached.
        4. Screenshots that specific review into the specific folder.
        """
        data = {
            "valid": False,
            "website": "",
            "phone": "",
            "toxic_review_text": "",
            "screenshot_path": ""
        }

        try:
            self.driver.get(url)
            time.sleep(2) 

            # --- STEP 1: SCRAPE METADATA ---
            try:
                web_btn = self.driver.find_element(By.CSS_SELECTOR, "a[data-item-id='authority']")
                data['website'] = web_btn.get_attribute("href")
            except:
                pass

            try:
                phone_btn = self.driver.find_element(By.CSS_SELECTOR, "button[data-item-id^='phone']")
                data['phone'] = phone_btn.get_attribute("aria-label").replace("Phone: ", "")
            except:
                pass

            # --- STEP 2: OPEN REVIEWS TAB ---
            try:
                reviews_tab = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, "//button//div[contains(text(), 'Reviews')]"))
                )
                reviews_tab.click()
                time.sleep(2)
            except:
                print("      [-] Could not open Reviews tab.")
                return None

            # --- STEP 3: SCROLL TO LOAD ---
            try:
                # Scroll deeper to increase odds of finding a photo review
                for _ in range(5): 
                    reviews = self.driver.find_elements(By.CSS_SELECTOR, "div[data-review-id]")
                    if reviews:
                        self.driver.execute_script("arguments[0].scrollIntoView(true);", reviews[-1])
                    time.sleep(1.5)
            except:
                pass 

            # --- STEP 4: SCAN FOR "VISUAL TOXICITY" ---
            reviews = self.driver.find_elements(By.CSS_SELECTOR, "div[data-review-id]")
            target_review = None
            found_rating = 5

            for review in reviews:
                try:
                    # 4A. Check Rating (1 or 2 Stars only)
                    star_elem = review.find_element(By.CSS_SELECTOR, "span[role='img']")
                    star_text = star_elem.get_attribute("aria-label") 
                    match = re.search(r"(\d+)", star_text)
                    if not match: continue
                    
                    rating = int(match.group(1))
                    if rating > 2: 
                        continue # Skip if 3, 4, or 5 stars

                    # 4B. CRITICAL CHECK: Does it have media?
                    # Google Maps displays attached photos as buttons with background-images.
                    # We look for a button style that contains 'background-image' inside the review.
                    try:
                        media_items = review.find_elements(By.XPATH, ".//button[contains(@style, 'background-image')]")
                        if len(media_items) == 0:
                            # Also check for video containers just in case
                            video_items = review.find_elements(By.TAG_NAME, "video")
                            if len(video_items) == 0:
                                continue # No media found, skip this review.
                    except:
                        continue
                    
                    # If we get here, we found a <=2 star review WITH media.
                    target_review = review
                    found_rating = rating
                    break 

                except:
                    continue

            if not target_review:
                print(f"      [-] Scanned {len(reviews)} reviews. No recent negative visual evidence found.")
                return None

            # --- STEP 5: CAPTURE EVIDENCE ---
            print(f"      [+] Found {found_rating}-star review WITH MEDIA. Capturing...")
            
            # Create the business-specific folder if it doesn't exist
            os.makedirs(evidence_folder, exist_ok=True)
            
            filename = f"evidence_{int(time.time())}.png"
            full_path = os.path.join(evidence_folder, filename)
            
            target_review.screenshot(full_path)
            data['screenshot_path'] = full_path
            
            # Extract Text
            try:
                text_elem = target_review.find_element(By.CSS_SELECTOR, ".wiI7pd")
                data['toxic_review_text'] = text_elem.text.replace("\n", " ")[:250]
            except:
                data['toxic_review_text'] = "[No text content]"

            data['valid'] = True
            return data

        except Exception as e:
            # print(f"      [!] Error: {e}")
            return None