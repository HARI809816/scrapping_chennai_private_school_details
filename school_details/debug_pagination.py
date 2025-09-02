#!/usr/bin/env python3
"""
Debug script to understand why pagination isn't working
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import time

def debug_pagination():
    # Setup Chrome
    options = Options()
    # Remove headless to see what's happening
    # options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)

    try:
        print("🔍 Starting pagination debug...")
        
        # Go to the schools page
        driver.get('https://www.chennaischooldirectory.com/schools')
        print(f"Initial URL: {driver.current_url}")
        time.sleep(5)
        
        # Scroll to bottom to see pagination
        driver.execute_script('window.scrollTo(0, document.body.scrollHeight);')
        time.sleep(3)
        
        # Get pagination HTML
        page_source = driver.page_source
        soup = BeautifulSoup(page_source, 'html.parser')
        pagination = soup.find('ul', class_='pagination')
        
        if pagination:
            print("\n📋 Current pagination HTML:")
            print(pagination.prettify())
            
            # Find all clickable elements in pagination
            li_elements = pagination.find_all('li')
            print(f"\n🔢 Found {len(li_elements)} pagination items:")
            
            for i, li in enumerate(li_elements):
                a_tag = li.find('a')
                if a_tag:
                    href = a_tag.get('href')
                    text = a_tag.get_text().strip()
                    classes = li.get('class', [])
                    print(f"  {i+1}. Text: '{text}' | Href: '{href}' | Classes: {classes}")
                    
                    # Check if it has FontAwesome icon
                    icon = a_tag.find('i')
                    if icon:
                        icon_classes = icon.get('class', [])
                        print(f"      → Has icon with classes: {icon_classes}")
        
        # Try to find and click next button
        print("\n🎯 Attempting to find next button...")
        
        selectors_to_try = [
            "//ul[@class='pagination']//a[i[@class='fa fa-angle-right']]",
            "//ul[@class='pagination']//a[@rel='next']",
            "//ul[@class='pagination']//li[position()=3]/a",  # Third li (should be next button)
            "//ul[@class='pagination']//a[contains(@href, '/schools/25')]",
        ]
        
        for i, selector in enumerate(selectors_to_try):
            try:
                print(f"\n🔍 Trying selector {i+1}: {selector}")
                elements = driver.find_elements(By.XPATH, selector)
                print(f"   Found {len(elements)} elements")
                
                for j, elem in enumerate(elements):
                    try:
                        href = elem.get_attribute('href')
                        text = elem.text.strip()
                        is_displayed = elem.is_displayed()
                        is_enabled = elem.is_enabled()
                        
                        print(f"   Element {j+1}: text='{text}', href='{href}', displayed={is_displayed}, enabled={is_enabled}")
                        
                        if is_displayed and is_enabled and href:
                            print(f"   ✅ This element looks clickable!")
                            
                            # Try to click it
                            print(f"   🖱️  Attempting to click...")
                            current_url = driver.current_url
                            
                            # Scroll to element
                            driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", elem)
                            time.sleep(2)
                            
                            # Click
                            elem.click()
                            time.sleep(5)
                            
                            new_url = driver.current_url
                            print(f"   🔄 URL changed from: {current_url}")
                            print(f"   🔄 URL changed to:   {new_url}")
                            
                            if new_url != current_url:
                                print(f"   🎉 SUCCESS! Page navigation worked!")
                                
                                # Check new page content
                                new_soup = BeautifulSoup(driver.page_source, 'html.parser')
                                new_pagination = new_soup.find('ul', class_='pagination')
                                if new_pagination:
                                    print("\n📋 New page pagination:")
                                    active_page = new_pagination.find('li', class_='active')
                                    if active_page:
                                        active_text = active_page.get_text().strip()
                                        print(f"   Active page: {active_text}")
                                
                                return True
                            else:
                                print(f"   ❌ URL didn't change - click may have failed")
                        
                    except Exception as e:
                        print(f"   ❌ Error with element {j+1}: {e}")
                        
            except Exception as e:
                print(f"   ❌ Error with selector: {e}")
        
        print("\n❌ No working next button found")
        return False
        
    except Exception as e:
        print(f"❌ Debug failed: {e}")
        return False
        
    finally:
        input("Press Enter to close browser...")
        driver.quit()

if __name__ == "__main__":
    debug_pagination()