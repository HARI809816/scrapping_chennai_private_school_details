# Chennai School Directory Scraper

A comprehensive Python web scraper to extract school contact details from https://www.chennaischooldirectory.com/schools across all pages.

## Features

- ✅ Scrapes all 20+ pages of the school directory
- ✅ Extracts detailed contact information for each school
- ✅ Saves data to CSV format for easy analysis
- ✅ Includes verification output during scraping
- ✅ Handles errors gracefully with retry logic
- ✅ Uses both requests and Selenium for robust scraping
- ✅ Respectful scraping with delays between requests

## Installation

1. Install required dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Run the Full Scraper
```bash
python main.py
```

This will:
1. Scrape all pages of the school directory
2. Visit each school's detail page
3. Extract contact details from the right side upper corner
4. Print verification output for each school
5. Save all data to `schools_data.csv`

### Test Website Access
```bash
python test_scraper.py
```

## Output

The scraper generates a CSV file (`schools_data.csv`) with the following columns:

- **school_name**: Name of the school
- **phone**: Contact phone numbers
- **email**: Email addresses
- **address**: School address
- **website**: School website URL
- **principal**: Principal's name (if available)
- **established**: Year established (if available)
- **board**: Board affiliation (CBSE, ICSE, etc.)
- **url**: Direct link to school's detail page

## Sample Output

During scraping, you'll see verification output like:

```
--- School #1 ---
Name: ABC International School
Phone: +91 9876543210, 044-12345678
Email: info@abcschool.com, principal@abcschool.com
Address: No. 123, Main Street, Chennai - 600001
Website: https://www.abcschool.com
URL: https://www.chennaischooldirectory.com/school/abc-international
--------------------------------------------------
```

## Features Explained

### Robust Data Extraction
- Uses multiple CSS selectors and patterns to find contact information
- Extracts phone numbers using regex patterns for Indian numbers
- Finds email addresses using standard email regex
- Locates addresses by searching for address-related keywords

### Error Handling
- Graceful handling of network timeouts
- Retry logic for failed requests
- Continues scraping even if individual schools fail
- Saves progress after each page

### Respectful Scraping
- Random delays between requests (2-4 seconds)
- Longer delays between pages (3-6 seconds)
- Rotates user agents to avoid blocking
- Uses proper HTTP headers

### Data Quality
- Removes duplicate entries
- Validates extracted data
- Provides summary statistics
- Handles special characters and encoding

## Technical Details

### Dependencies
- `requests`: HTTP library for web requests
- `beautifulsoup4`: HTML parsing
- `selenium`: Browser automation for JavaScript-heavy pages
- `pandas`: Data manipulation and CSV export
- `fake-useragent`: User agent rotation

### Architecture
- `ChennaiSchoolScraper`: Main scraper class
- Modular design with separate methods for each functionality
- Comprehensive logging for debugging
- Clean resource management

## Troubleshooting

### Common Issues

1. **ChromeDriver not found**: The script automatically downloads ChromeDriver using webdriver-manager

2. **Website blocking**: The scraper uses random delays and user agent rotation to minimize blocking

3. **Network timeouts**: Increase timeout values in the code if needed

4. **Missing data**: Some schools may not have complete contact information available

### Performance Tips

- Run during off-peak hours for better success rates
- Monitor the output for any recurring errors
- Check the CSV file periodically to ensure data is being saved

## Legal and Ethical Considerations

- This scraper is for educational and research purposes
- Respects robots.txt and implements reasonable delays
- Does not overload the target server
- Users should comply with the website's terms of service

## Support

If you encounter any issues:
1. Check the console output for error messages
2. Verify your internet connection
3. Ensure all dependencies are installed correctly
4. Try running the test script first

## License

This project is for educational purposes. Please use responsibly and in accordance with the target website's terms of service.