#!/usr/bin/env python3
"""
Chennai School Directory Scraper - Fixed Pagination Version 3
Scrapes school contact details from https://www.chennaischooldirectory.com/schools
Fixed to work with the actual pagination structure found on the website
"""

import requests
from bs4 import BeautifulSoup
import csv
import time
import random
from urllib.parse import urljoin, urlparse, parse_qs
from fake_useragent import UserAgent
import pandas as pd
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementClickInterceptedException
import sys
import re

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ChennaiSchoolScraper:
    def __init__(self):
        self.base_url = "https://www.chennaischooldirectory.com"
        self.schools_url = "https://www.chennaischooldirectory.com/schools"
        self.ua = UserAgent()
        self.session = requests.Session()
        self.schools_data = []
        self.setup_selenium()
        
    def setup_selenium(self):
        """Setup Selenium WebDriver with Chrome"""
        try:
            chrome_options = Options()
            chrome_options.add_argument("--headless")  # Run in background
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument(f"--user-agent={self.ua.random}")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            logger.info("Selenium WebDriver setup completed")
        except Exception as e:
            logger.error(f"Failed to setup Selenium: {e}")
            sys.exit(1)
    
    def wait_and_scroll(self, wait_time=3):
        """Wait and scroll to load dynamic content"""
        time.sleep(wait_time)
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1)
        self.driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(1)
    
    def is_valid_school_url(self, url):
        """Check if URL is a valid school detail page"""
        if not url or 'chennaischooldirectory.com' not in url:
            return False
        
        # Exclude non-school pages
        excluded_patterns = [
            '/about-us', '/contact-us', '/sign-in', '/login', '/register',
            '/submit-listing', '/privacy-policy', '/terms', '/schools/25',
            '/schools/475', '/schools$', '/schools/$'
        ]
        
        for pattern in excluded_patterns:
            if pattern in url.lower():
                return False
        
        # Only include actual school detail pages
        valid_patterns = [
            '/school-detail/',
            '/school/'
        ]
        
        return any(pattern in url.lower() for pattern in valid_patterns)
    
    def extract_school_links_from_current_page(self):
        """Extract only valid school detail page links from current page"""
        school_links = []
        try:
            # Wait for page to load
            self.wait_and_scroll()
            
            # Get page source and parse
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # Look specifically for "View Details" buttons and school detail links
            view_details_links = soup.find_all('a', string=re.compile(r'View Details', re.IGNORECASE))
            
            for link in view_details_links:
                href = link.get('href')
                if href:
                    full_url = urljoin(self.base_url, href)
                    if self.is_valid_school_url(full_url) and full_url not in school_links:
                        school_links.append(full_url)
            
            # Also look for links with school-detail in href
            detail_links = soup.find_all('a', href=re.compile(r'/school-detail/', re.IGNORECASE))
            
            for link in detail_links:
                href = link.get('href')
                if href:
                    full_url = urljoin(self.base_url, href)
                    if self.is_valid_school_url(full_url) and full_url not in school_links:
                        school_links.append(full_url)
            
            # Try Selenium approach for dynamic content
            try:
                selenium_links = self.driver.find_elements(By.XPATH, "//a[contains(text(), 'View Details') or contains(@href, 'school-detail')]")
                for link in selenium_links:
                    try:
                        href = link.get_attribute('href')
                        if href and self.is_valid_school_url(href) and href not in school_links:
                            school_links.append(href)
                    except:
                        continue
            except Exception as e:
                logger.debug(f"Error finding links with Selenium: {e}")
            
            logger.info(f"Found {len(school_links)} valid school links on current page")
            return school_links
            
        except Exception as e:
            logger.error(f"Error extracting school links: {e}")
            return []
    
    def click_next_page(self):
        """Go to the next page using offset calculation instead of clicking"""
        try:
            current_url = self.driver.current_url.strip("/")

            # Page 1 has no offset
            if current_url.endswith("schools"):
                next_offset = 25
            else:
                try:
                    offset = int(current_url.split("/schools/")[1])
                except:
                    logger.warning(f"Could not parse offset from {current_url}")
                    return False

                next_offset = offset + 25

            # Stop if we exceed the last page (475 = page 20)
            if next_offset > 475:
                logger.info("Reached last page")
                return False

            next_url = f"{self.base_url}/schools/{next_offset}"
            self.driver.get(next_url)
            time.sleep(5)

            logger.info(f"Navigated to next page: {next_url}")
            return True
        except Exception as e:
            logger.error(f"Error navigating to next page: {e}")
            return False

    
    def get_current_page_number(self):
        """Get current page number from URL or page content"""
        try:
            current_url = self.driver.current_url
            
            # Check for /schools/25 pattern (page 2), /schools/50 (page 3), etc.
            if '/schools/' in current_url and current_url != self.schools_url:
                # Extract number from URL like /schools/25
                url_parts = current_url.split('/schools/')
                if len(url_parts) > 1:
                    try:
                        offset = int(url_parts[1])
                        # Assuming 25 schools per page: page = (offset / 25) + 1
                        page = (offset // 25) + 1
                        return page
                    except ValueError:
                        pass
            
            # Try to find active page number in pagination
            try:
                active_element = self.driver.find_element(By.XPATH, "//ul[@class='pagination']//li[contains(@class, 'active')]/a")
                text = active_element.text.strip()
                if text.isdigit():
                    return int(text)
            except:
                pass
            
            return 1  # Default to page 1
            
        except Exception:
            return 1
    
    def extract_contact_details(self, school_url):
        """Extract contact details from school detail page"""
        try:
            self.driver.get(school_url)
            time.sleep(random.uniform(3, 5))
            
            # Wait for page to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            content = self.driver.page_source
            soup = BeautifulSoup(content, 'html.parser')
            
            # Initialize contact data
            contact_data = {
                'school_name': '',
                'phone': '',
                'email': '',
                'address': '',
                'website': '',
                'principal': '',
                'established': '',
                'board': '',
                'url': school_url
            }
            
            # Get all text for comprehensive extraction
            all_text = soup.get_text()
            
            # Extract school name - multiple strategies
            name_selectors = [
                'h1', 'h2', 'h3', '.school-name', '.title', '.name',
                '[class*="name"]', '[class*="title"]', '.page-title'
            ]
            
            for selector in name_selectors:
                name_elem = soup.select_one(selector)
                if name_elem and name_elem.get_text().strip():
                    name_text = name_elem.get_text().strip()
                    if len(name_text) > 3 and len(name_text) < 100:  # Reasonable name length
                        contact_data['school_name'] = name_text
                        break
            
            # Enhanced phone number extraction
            phone_patterns = [
                r'(?:phone|tel|mobile|call|contact)[\s:]*([+\d\s\-\(\)]{10,})',
                r'(\+91[\s\-]?[6-9]\d{9})',
                r'([6-9]\d{9})',
                r'(\d{2,4}[\s\-]?\d{6,8})',
                r'(\d{3}[\s\-]?\d{3}[\s\-]?\d{4})',
                r'(\(\d{2,4}\)[\s\-]?\d{6,8})'
            ]
            
            found_phones = []
            for pattern in phone_patterns:
                matches = re.findall(pattern, all_text, re.IGNORECASE)
                for match in matches:
                    # Clean and validate phone number
                    clean_phone = re.sub(r'[^\d+]', '', match)
                    if len(clean_phone) >= 10:
                        found_phones.append(match.strip())
            
            if found_phones:
                contact_data['phone'] = ', '.join(list(set(found_phones))[:3])  # Limit to 3 numbers
            
            # Enhanced email extraction
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, all_text)
            if emails:
                # Filter out common non-school emails
                valid_emails = [email for email in emails if not any(
                    domain in email.lower() for domain in ['facebook.com', 'twitter.com', 'google.com']
                )]
                if valid_emails:
                    contact_data['email'] = ', '.join(list(set(valid_emails))[:2])  # Limit to 2 emails
            
            # Enhanced address extraction
            address_patterns = [
                r'(?:address|location|situated|located)[\s:]*([^\n\r]{20,200})',
                r'(?:no\.?\s*\d+[^,\n]*,\s*[^,\n]*,\s*[^,\n]*)',
                r'(\d+[^,\n]*street[^,\n]*,\s*[^,\n]*)',
                r'(\d+[^,\n]*road[^,\n]*,\s*[^,\n]*)',
            ]
            
            for pattern in address_patterns:
                matches = re.findall(pattern, all_text, re.IGNORECASE | re.DOTALL)
                if matches:
                    for match in matches:
                        clean_address = ' '.join(match.strip().split())
                        if len(clean_address) > 20 and len(clean_address) < 200:
                            contact_data['address'] = clean_address
                            break
                    if contact_data['address']:
                        break
            
            # Look for address in structured data or specific divs
            if not contact_data['address']:
                address_containers = soup.find_all(['div', 'p', 'span'], 
                    class_=lambda x: x and any(keyword in x.lower() for keyword in ['address', 'location', 'contact']))
                
                for container in address_containers:
                    text = container.get_text().strip()
                    if len(text) > 20 and any(keyword in text.lower() for keyword in ['chennai', 'tamil nadu', 'road', 'street']):
                        contact_data['address'] = ' '.join(text.split())[:200]
                        break
            
            # Enhanced website extraction
            website_links = soup.find_all('a', href=True)
            for link in website_links:
                href = link.get('href')
                if href and href != school_url:
                    if any(domain in href.lower() for domain in ['www.', 'http']) and 'chennaischooldirectory.com' not in href:
                        contact_data['website'] = href
                        break
            
            # Extract additional information
            info_text_lower = all_text.lower()
            
            # Principal name
            principal_patterns = [
                r'principal[\s:]*([a-zA-Z\s\.]{5,50})',
                r'headmaster[\s:]*([a-zA-Z\s\.]{5,50})',
                r'head[\s:]*([a-zA-Z\s\.]{5,50})'
            ]
            
            for pattern in principal_patterns:
                match = re.search(pattern, info_text_lower, re.IGNORECASE)
                if match:
                    principal_name = match.group(1).strip()
                    if len(principal_name) > 3:
                        contact_data['principal'] = principal_name.title()
                        break
            
            # Established year
            year_patterns = [
                r'established[\s:]*(\d{4})',
                r'founded[\s:]*(\d{4})',
                r'since[\s:]*(\d{4})'
            ]
            
            for pattern in year_patterns:
                match = re.search(pattern, info_text_lower, re.IGNORECASE)
                if match:
                    year = match.group(1)
                    if 1900 <= int(year) <= 2024:
                        contact_data['established'] = year
                        break
            
            # Board affiliation
            boards = ['cbse', 'icse', 'state board', 'ib', 'igcse', 'matriculation', 'anglo indian']
            for board in boards:
                if board in info_text_lower:
                    contact_data['board'] = board.upper()
                    break
            
            # Verify we have meaningful data
            has_contact_info = any([
                contact_data['phone'], 
                contact_data['email'], 
                contact_data['address']
            ])
            
            if has_contact_info or contact_data['school_name']:
                logger.info(f"✓ Extracted details for: {contact_data['school_name'][:50]}...")
                return contact_data
            else:
                logger.warning(f"✗ No useful data found for: {school_url}")
                return None  # Return None for invalid data
                
        except Exception as e:
            logger.error(f"Error extracting contact details from {school_url}: {e}")
            return None
    
    def scrape_all_schools(self):
        """Main scraping function with proper pagination navigation"""
        try:
            logger.info("Starting Chennai School Directory scraping with proper pagination...")
            
            # Navigate to first page
            self.driver.get(self.schools_url)
            self.wait_and_scroll(5)  # Wait for initial page load
            
            school_count = 0
            page_count = 0
            max_pages = 25  # Safety limit
            
            while page_count < max_pages:
                page_count += 1
                current_page = self.get_current_page_number()
                
                logger.info(f"\n--- Processing Page {page_count} (URL Page: {current_page}) ---")
                logger.info(f"Current URL: {self.driver.current_url}")
                
                # Extract school links from current page
                school_links = self.extract_school_links_from_current_page()
                
                if not school_links:
                    logger.warning(f"No valid school links found on page {page_count}")
                    if not self.click_next_page():
                        logger.info("No more pages available")
                        break
                    continue
                
                # Process each school on current page
                for i, school_url in enumerate(school_links, 1):
                    school_count += 1
                    logger.info(f"Processing school {i}/{len(school_links)} on page {page_count} (Total: {school_count})")
                    
                    contact_data = self.extract_contact_details(school_url)
                    
                    if contact_data:
                        self.schools_data.append(contact_data)
                        
                        # Print verification output
                        print(f"\n--- School #{len(self.schools_data)} ---")
                        print(f"Name: {contact_data['school_name']}")
                        print(f"Phone: {contact_data['phone']}")
                        print(f"Email: {contact_data['email']}")
                        print(f"Address: {contact_data['address'][:100]}..." if len(contact_data['address']) > 100 else f"Address: {contact_data['address']}")
                        print(f"Website: {contact_data['website']}")
                        print(f"Principal: {contact_data['principal']}")
                        print(f"Established: {contact_data['established']}")
                        print(f"Board: {contact_data['board']}")
                        print(f"URL: {contact_data['url']}")
                        print("-" * 50)
                    
                    time.sleep(random.uniform(2, 4))  # Respectful delay
                
                # Save progress after each page
                self.save_to_csv()
                logger.info(f"Page {page_count} completed. Total valid schools processed: {len(self.schools_data)}")
                
                # ✅ Go back to the listing page before paginating
                if "school-detail" in self.driver.current_url:
                    offset = (page_count - 1) * 25
                    if offset == 0:
                        listing_url = f"{self.base_url}/schools"
                    else:
                        listing_url = f"{self.base_url}/schools/{offset}"
                    logger.info(f"Returning to listing page: {listing_url}")
                    self.driver.get(listing_url)
                    time.sleep(3)
                
                # Move to next page
                if not self.click_next_page():
                    logger.info("No more pages available - scraping completed")
                    break
                
                time.sleep(random.uniform(3, 6))  # Longer delay between pages
            
            logger.info(f"\n🎉 Scraping completed! Total valid schools processed: {len(self.schools_data)} across {page_count} pages")
        
        except KeyboardInterrupt:
            logger.info("\nScraping interrupted by user. Saving current progress...")
            self.save_to_csv()
        except Exception as e:
            logger.error(f"Error during scraping: {e}")
        finally:
            self.cleanup()

    
    def save_to_csv(self):
        """Save scraped data to CSV file"""
        try:
            if not self.schools_data:
                logger.warning("No data to save")
                return
            
            filename = 'schools_data_fixed_v3.csv'
            
            # Define CSV headers
            headers = [
                'school_name', 'phone', 'email', 'address', 
                'website', 'principal', 'established', 'board', 'url'
            ]
            
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=headers)
                writer.writeheader()
                writer.writerows(self.schools_data)
            
            logger.info(f"✅ Data saved to {filename} ({len(self.schools_data)} schools)")
            
            # Also create a summary
            df = pd.DataFrame(self.schools_data)
            summary = {
                'Total Schools': len(df),
                'Schools with Phone': len(df[df['phone'] != '']),
                'Schools with Email': len(df[df['email'] != '']),
                'Schools with Address': len(df[df['address'] != '']),
                'Schools with Website': len(df[df['website'] != '']),
            }
            
            print(f"\n📊 SCRAPING SUMMARY:")
            for key, value in summary.items():
                print(f"{key}: {value}")
            
        except Exception as e:
            logger.error(f"Error saving to CSV: {e}")
    
    def cleanup(self):
        """Cleanup resources"""
        try:
            if hasattr(self, 'driver'):
                self.driver.quit()
            if hasattr(self, 'session'):
                self.session.close()
            logger.info("Cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

def main():
    """Main function"""
    print("🚀 Chennai School Directory Scraper - Fixed Pagination Version 3")
    print("=" * 70)
    
    scraper = ChennaiSchoolScraper()
    
    try:
        scraper.scrape_all_schools()
    except Exception as e:
        logger.error(f"Scraping failed: {e}")
    finally:
        scraper.cleanup()
    
    print("\n✅ Scraping process completed!")
    print("📁 Check 'schools_data_fixed_v3.csv' for the extracted data")

if __name__ == "__main__":
    main()