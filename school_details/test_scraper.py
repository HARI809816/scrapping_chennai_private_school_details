#!/usr/bin/env python3
"""
Test script to verify the Chennai School Directory Scraper
This will do a quick test on the first page only
"""

import requests
from bs4 import BeautifulSoup
import time
import random
from urllib.parse import urljoin
from fake_useragent import UserAgent

def test_website_access():
    """Test if we can access the website"""
    try:
        ua = UserAgent()
        headers = {
            'User-Agent': ua.random,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        }
        
        url = "https://www.chennaischooldirectory.com/schools"
        response = requests.get(url, headers=headers, timeout=30)
        
        print(f"✅ Website accessible: {response.status_code}")
        print(f"Content length: {len(response.text)} characters")
        
        # Parse and look for school elements
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Look for common school listing patterns
        links = soup.find_all('a', href=True)
        school_links = [link for link in links if any(keyword in link.get('href', '').lower() 
                       for keyword in ['school', 'view', 'detail'])]
        
        print(f"Found {len(school_links)} potential school links")
        
        if school_links:
            print("Sample links:")
            for i, link in enumerate(school_links[:5]):
                print(f"  {i+1}. {link.get('href')} - {link.get_text().strip()[:50]}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error accessing website: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Chennai School Directory Scraper")
    print("=" * 50)
    test_website_access()