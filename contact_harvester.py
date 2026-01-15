import re
import time
from selenium.webdriver.common.by import By
from selenium.common.exceptions import WebDriverException

class ContactHarvester:
    def __init__(self, driver):
        self.driver = driver
        # Regex for standard email patterns
        self.EMAIL_REGEX = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        # Junk filters to avoid false positives
        self.IGNORE_DOMAINS = ['sentry.io', 'example.com', 'domain.com', 'wix.com', 'wordpress.com', 'cloudflare.com']
        self.IGNORE_EXTENSIONS = ['.png', '.jpg', '.jpeg', '.gif', '.css', '.js']

    def _extract_from_page(self):
        """Scrapes visible text and 'mailto:' links from the current page."""
        found_emails = set()
        
        try:
            # 1. Check 'mailto:' links (Highest Accuracy)
            mailtos = self.driver.find_elements(By.XPATH, "//a[starts-with(@href, 'mailto:')]")
            for link in mailtos:
                href = link.get_attribute('href')
                if href:
                    clean_email = href.replace('mailto:', '').split('?')[0]
                    found_emails.add(clean_email)

            # 2. Regex scan of the entire body text
            page_text = self.driver.find_element(By.TAG_NAME, "body").text
            raw_matches = re.findall(self.EMAIL_REGEX, page_text)
            for email in raw_matches:
                found_emails.add(email)
                
        except Exception:
            pass # Page might be empty or broken

        return found_emails

    def _is_valid_email(self, email):
        """Filters out junk emails and file extensions."""
        email = email.lower()
        
        # Check extensions (avoid 'image@2x.png')
        if any(email.endswith(ext) for ext in self.IGNORE_EXTENSIONS):
            return False
            
        # Check junk domains
        domain = email.split('@')[-1]
        if domain in self.IGNORE_DOMAINS:
            return False
            
        return True

    def harvest(self, url):
        """
        Main entry point. Visits URL -> Scans -> Checks Contact Page if needed.
        Returns: String (comma-separated emails) or "N/A"
        """
        if not url:
            return "N/A"

        harvested = set()
        
        print(f"      [~] Harvester visiting: {url}")
        try:
            self.driver.set_page_load_timeout(15) # Don't get stuck on slow sites
            self.driver.get(url)
            time.sleep(2) # Let JS load
            
            # PHASE 1: HOME PAGE SCAN
            harvested.update(self._extract_from_page())

            # PHASE 2: CONTACT PAGE HUNT (If we have < 2 emails)
            if len(harvested) < 1:
                try:
                    # Look for links containing "Contact" or "About"
                    contact_link = self.driver.find_element(By.XPATH, "//a[contains(translate(text(), 'C', 'c'), 'contact')]")
                    contact_href = contact_link.get_attribute('href')
                    
                    if contact_href:
                        print(f"      [~] Moving to Contact Page: {contact_href}")
                        self.driver.get(contact_href)
                        time.sleep(2)
                        harvested.update(self._extract_from_page())
                except:
                    pass # No contact link found, stick with what we have

        except Exception as e:
            print(f"      [!] Website connection failed: {e}")
            return "Dead_Link"

        # PHASE 3: CLEANUP
        valid_emails = [e for e in harvested if self._is_valid_email(e)]
        
        if valid_emails:
            print(f"      [$] Success. Found: {valid_emails}")
            return ", ".join(valid_emails)
        else:
            print("      [-] Dry hole. No emails found.")
            return "N/A"

# --- TEST BLOCK (Run this file directly to test) ---
if __name__ == "__main__":
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    
    # Test Setup
    opts = Options()
    opts.add_argument("--headless")
    driver = webdriver.Chrome(options=opts)
    
    harvester = ContactHarvester(driver)
    
    # Test URL (Replace with a known plumber/dentist site)
    test_url = input("Enter test URL: ")
    print(harvester.harvest(test_url))
    
    driver.quit()