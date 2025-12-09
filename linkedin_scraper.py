import asyncio
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
import config


class LinkedInJobScraper:
    def __init__(self, keyword: str, location: str, exact_match: bool = False):
        self.keyword = keyword
        self.location = location
        self.exact_match = exact_match
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.jobs_data: List[Dict] = []
        self.search_url: str = ""  # Store search URL for navigation
        
        # Create output directory if it doesn't exist
        Path(config.OUTPUT_DIR).mkdir(exist_ok=True)
        
        # Set output filename (single file, no timestamp)
        self.output_filename = f"{config.OUTPUT_DIR}/linkedin_jobs_{self.keyword.replace(' ', '_')}_{self.location.replace(' ', '_')}.json"
    
    async def initialize_browser(self):
        """Initialize browser and load session if available"""
        print("Initializing browser...")
        playwright = await async_playwright().start()
        
        self.browser = await playwright.chromium.launch(
            headless=config.HEADLESS,
            slow_mo=500  # Slow down actions for better stability
        )
        
        # Check if session file exists
        if os.path.exists(config.SESSION_FILE):
            print("Loading saved session...")
            with open(config.SESSION_FILE, 'r') as f:
                storage_state = json.load(f)
            self.context = await self.browser.new_context(storage_state=storage_state)
        else:
            print("No saved session found. Manual login required.")
            self.context = await self.browser.new_context()
        
        self.page = await self.context.new_page()
        self.page.set_default_timeout(config.BROWSER_TIMEOUT)
    
    async def login(self):
        """Handle manual login and save session"""
        print("\n" + "="*50)
        print("MANUAL LOGIN REQUIRED")
        print("="*50)
        print("Please log in to LinkedIn in the browser window.")
        print("After successful login, press ENTER here to continue...")
        print("="*50 + "\n")
        
        await self.page.goto(config.LINKEDIN_LOGIN_URL)
        
        # Wait for user to complete login
        input("Press ENTER after you've logged in...")
        
        # Verify login by checking if we're redirected
        await self.page.wait_for_timeout(2000)
        current_url = self.page.url
        
        if "feed" in current_url or "mynetwork" in current_url:
            print("✓ Login successful!")
            
            # Save session
            storage_state = await self.context.storage_state()
            with open(config.SESSION_FILE, 'w') as f:
                json.dump(storage_state, f)
            print(f"✓ Session saved to {config.SESSION_FILE}")
        else:
            print("⚠ Login verification unclear. Proceeding anyway...")
    
    async def check_login_status(self):
        """Check if user is logged in"""
        # If session file exists, assume it's valid and skip check
        if os.path.exists(config.SESSION_FILE):
            print("✓ Using saved session (skipping login check)")
            return True
        
        # Only check if no session file exists
        try:
            await self.page.goto("https://www.linkedin.com/feed/", wait_until='domcontentloaded', timeout=15000)
            await self.page.wait_for_timeout(2000)
            
            current_url = self.page.url
            if "login" in current_url or "authwall" in current_url:
                print("Session expired or invalid. Please log in.")
                await self.login()
                return False
            
            print("✓ Already logged in")
            return True
        except Exception as e:
            print(f"⚠ Could not verify login status: {e}")
            print("Proceeding anyway...")
            return True
    
    async def navigate_to_jobs_search(self):
        """Navigate to LinkedIn jobs search with keyword and location"""
        print(f"\nSearching for: '{self.keyword}' in '{self.location}'")
        
        # Apply exact match if enabled (wraps keyword in quotes)
        search_keyword = self.keyword
        if self.exact_match:
            search_keyword = f'"{self.keyword}"'
            print(f"   Using exact match search")
        
        # Construct search URL with parameters
        from urllib.parse import quote
        self.search_url = f"{config.LINKEDIN_JOBS_URL}?keywords={quote(search_keyword)}&location={quote(self.location)}"
        
        print(f"Navigating to: {self.search_url}")
        
        try:
            # Use domcontentloaded instead of load for faster page ready
            await self.page.goto(self.search_url, wait_until='domcontentloaded', timeout=60000)
            print("✓ Page loaded")
            
            # Wait a bit for content to render
            await self.page.wait_for_timeout(5000)
            
            # Check if we're on a login page
            current_url = self.page.url
            if "login" in current_url or "authwall" in current_url:
                print("⚠ Redirected to login page. Session may have expired.")
                print("Please delete 'linkedin_session.json' and run again to re-login.")
                return False
            
            print("✓ Job search page loaded successfully")
            return True
            
        except Exception as e:
            print(f"❌ Error navigating to jobs page: {e}")
            print("This might be due to slow internet or LinkedIn blocking.")
            return False
    
    async def extract_job_data(self, job_card) -> Optional[Dict]:
        """Extract data from a single job card"""
        try:
            job_data = {}
            
            # Job Title - try multiple selectors
            title_selectors = [
                '.base-search-card__title',
                'h3.base-search-card__title',
                '.job-card-list__title',
                'a[data-tracking-control-name="public_jobs_jserp-result_search-card"]',
                '.job-card-container__link',
                'a.job-card-container__link'
            ]
            job_data['title'] = "N/A"
            for selector in title_selectors:
                try:
                    elem = await job_card.query_selector(selector)
                    if elem:
                        job_data['title'] = (await elem.inner_text()).strip()
                        break
                except:
                    continue
            
            # Company Name - improved selectors
            company_selectors = [
                '.base-search-card__subtitle',
                'h4.base-search-card__subtitle',
                '.job-card-container__company-name',
                '.job-card-container__primary-description',
                'a.job-card-container__link + div',
                'div.artdeco-entity-lockup__subtitle',
                'span.job-card-container__primary-description',
                '[class*="company"]',
            ]
            job_data['company'] = "N/A"
            for selector in company_selectors:
                try:
                    elem = await job_card.query_selector(selector)
                    if elem:
                        text = (await elem.inner_text()).strip()
                        # Filter out common non-company text
                        if text and text not in ['Remote', 'On-site', 'Hybrid'] and len(text) > 1:
                            job_data['company'] = text
                            break
                except:
                    continue
            
            # Location - improved selectors
            location_selectors = [
                '.job-search-card__location',
                '.job-card-container__metadata-item',
                'span.job-card-container__metadata-item',
                'div.artdeco-entity-lockup__caption',
                '[class*="location"]',
                '.job-card-list__entity-info',
            ]
            job_data['location'] = "N/A"
            for selector in location_selectors:
                try:
                    elem = await job_card.query_selector(selector)
                    if elem:
                        text = (await elem.inner_text()).strip()
                        # Basic validation that it looks like a location
                        if text and len(text) > 1:
                            job_data['location'] = text
                            break
                except:
                    continue
            
            # Job Link - try multiple selectors
            link_selectors = [
                'a.base-card__full-link',
                'a[data-tracking-control-name="public_jobs_jserp-result_search-card"]',
                'a.job-card-container__link',
                'a.job-card-list__title',
                'a[href*="/jobs/"]'
            ]
            job_data['job_url'] = "N/A"
            for selector in link_selectors:
                try:
                    elem = await job_card.query_selector(selector)
                    if elem:
                        href = await elem.get_attribute('href')
                        if href and ('jobs' in href.lower() or href.startswith('/')):
                            # Make sure URL is absolute
                            if href.startswith('/'):
                                job_data['job_url'] = f"https://www.linkedin.com{href}"
                            elif href.startswith('http'):
                                job_data['job_url'] = href
                            else:
                                job_data['job_url'] = href
                            break
                except:
                    continue
            
            # Extract job ID from URL
            if job_data['job_url'] != "N/A":
                try:
                    # Extract job ID from URL like .../jobs/view/123456789/...
                    if 'jobs/view/' in job_data['job_url']:
                        job_id = job_data['job_url'].split('jobs/view/')[1].split('/')[0].split('?')[0]
                        job_data['job_id'] = job_id
                    else:
                        job_data['job_id'] = "N/A"
                except:
                    job_data['job_id'] = "N/A"
            else:
                job_data['job_id'] = "N/A"
            
            # Posted Date - improved extraction
            job_data['posted_date'] = "N/A"
            try:
                # Try to get from time element
                date_elem = await job_card.query_selector('time')
                if date_elem:
                    datetime_attr = await date_elem.get_attribute('datetime')
                    if datetime_attr:
                        job_data['posted_date'] = datetime_attr
                    else:
                        # Get the visible text if no datetime attribute
                        date_text = (await date_elem.inner_text()).strip()
                        if date_text:
                            job_data['posted_date'] = date_text
                
                # If no time element, try other selectors
                if job_data['posted_date'] == "N/A":
                    date_selectors = [
                        '.job-search-card__listdate',
                        '[class*="job-card-container__metadata"]',
                        '[class*="listdate"]'
                    ]
                    for selector in date_selectors:
                        try:
                            elem = await job_card.query_selector(selector)
                            if elem:
                                date_text = (await elem.inner_text()).strip()
                                if date_text:
                                    job_data['posted_date'] = date_text
                                    break
                        except:
                            continue
            except Exception as e:
                pass
            
            # Additional metadata
            job_data['scraped_at'] = datetime.now().isoformat()
            job_data['search_keyword'] = self.keyword
            job_data['search_location'] = self.location
            
            return job_data
            
        except Exception as e:
            print(f"⚠ Error extracting job data: {e}")
            return None
    
    async def get_job_details(self, job_url: str, search_url: str = None) -> Dict:
        """Get detailed information from job posting page"""
        details = {}
        detail_page = None
        
        try:
            # Open job in new tab (required to avoid losing search results context)
            detail_page = await self.context.new_page()
            detail_page.set_default_timeout(30000)
            
            await detail_page.goto(job_url, wait_until='domcontentloaded', timeout=config.JOB_DETAIL_TIMEOUT)
            
            # Wait for the main content to load
            try:
                await detail_page.wait_for_selector('.jobs-unified-top-card, .job-view-layout', timeout=10000)
            except:
                pass
            
            await detail_page.wait_for_timeout(4000)  # Additional wait for dynamic content
            
            # Get the entire page text for extraction
            try:
                page_text = await detail_page.evaluate('() => document.body.innerText')
            except:
                page_text = ""
            
            # Posted Date - Extract from the specific container
            details['posted_date'] = "N/A"
            
            try:
                # Target the exact container from your screenshot
                container = await detail_page.query_selector('.job-details-jobs-unified-top-card__primary-description-container')
                
                if container:
                    # Get all tvm__text spans in this container
                    spans = await container.query_selector_all('span.tvm__text')
                    
                    for span in spans:
                        try:
                            text = await span.inner_text()
                            text = text.strip().strip('"').strip()  # Clean up
                            
                            # Skip separators and empty text
                            if not text or text == '·':
                                continue
                            
                            # Skip location indicators
                            location_keywords = ['remote', 'on-site', 'hybrid', 'onsite', 'on site']
                            if any(kw in text.lower() for kw in location_keywords):
                                continue
                            
                            # Must have a number AND date-related keyword
                            has_number = bool(re.search(r'\d+', text))
                            
                            # Date keywords (English and Vietnamese)
                            date_keywords = [
                                'ago', 'trước',  # ago
                                'hour', 'giờ',   # hour
                                'day', 'ngày',   # day
                                'week', 'tuần',  # week
                                'month', 'tháng',  # month
                                'year', 'năm'    # year
                            ]
                            
                            has_date_keyword = any(kw in text.lower() for kw in date_keywords)
                            
                            if has_number and has_date_keyword:
                                details['posted_date'] = text
                                break
                        except:
                            continue
            except Exception as e:
                pass
            
            # Job Description - improved extraction
            details['description'] = "N/A"
            description_selectors = [
                '.description__text',
                '.show-more-less-html__markup',
                '.jobs-description__content',
                '[class*="description"]',
                '.core-section-container__content',
                'article.jobs-description'
            ]
            
            for selector in description_selectors:
                try:
                    desc_elem = await detail_page.query_selector(selector)
                    if desc_elem:
                        desc_text = (await desc_elem.inner_text()).strip()
                        if desc_text and len(desc_text) > 50:  # Ensure it's substantial content
                            details['description'] = desc_text
                            break
                except:
                    continue
            
            # Number of applicants - Extract from the specific container
            details['applicants'] = "N/A"
            
            try:
                # Target the exact container from your screenshot
                container = await detail_page.query_selector('.job-details-jobs-unified-top-card__primary-description-container')
                
                if container:
                    # Get all tvm__text spans in this container
                    spans = await container.query_selector_all('span.tvm__text')
                    
                    for span in spans:
                        try:
                            text = await span.inner_text()
                            text = text.strip().strip('"').strip()  # Clean up
                            
                            # Skip separators and empty text
                            if not text or text == '·':
                                continue
                            
                            # Check for applicant patterns (English or Vietnamese)
                            # English: "44 people clicked apply", "50 applicants", "Be among the first 25 applicants"
                            # Vietnamese: "Hơn 100 người đã nhấp vào ứng tuyển", "100 người", "ứng tuyển"
                            
                            applicant_keywords = [
                                'applicant',      # English: applicants
                                'clicked',        # English: clicked
                                'apply',          # English: apply
                                'người',          # Vietnamese: people/person
                                'nhấp',           # Vietnamese: clicked/click
                                'ứng tuyển',      # Vietnamese: apply
                                'ứng viên',       # Vietnamese: candidate
                                'hơn',            # Vietnamese: over/more than
                            ]
                            
                            # Must contain a number (with possible text like "Hơn 100" = Over 100)
                            has_number = bool(re.search(r'\d+', text))
                            has_applicant_keyword = any(kw in text.lower() for kw in applicant_keywords)
                            
                            # Additional check: longer text (applicant info is usually longer)
                            is_substantial = len(text) > 10
                            
                            if has_number and has_applicant_keyword and is_substantial:
                                details['applicants'] = text
                                break
                        except:
                            continue
            except Exception as e:
                pass
            
        except Exception as e:
            print(f"⚠ Error getting job details: {e}")
        
        finally:
            # Always close the detail page tab
            if detail_page:
                try:
                    await detail_page.close()
                except:
                    pass
        
        return details
    
    async def scrape_jobs(self):
        """Main scraping logic"""
        print("\n" + "="*50)
        print("STARTING JOB SCRAPING")
        print("="*50 + "\n")
        
        page_num = 1
        jobs_scraped = 0
        
        while page_num <= config.MAX_PAGES and jobs_scraped < config.MAX_JOBS_PER_SEARCH:
            print(f"\n--- Page {page_num} ---")
            
            # Wait for job cards to load
            await self.page.wait_for_timeout(config.DELAY_BETWEEN_PAGES * 1000)
            
            # Scroll within the job list container to load all jobs (LinkedIn lazy loads)
            print("📜 Scrolling job list to load all jobs...")
            
            # Method 1: Try to find the scrollable container with various selectors
            job_list_selectors = [
                '.jobs-search-results-list',
                '.jobs-search__results-list',
                'ul.jobs-search__results-list',
                '.scaffold-layout__list-container',
                '.jobs-search-results__list',
                'div.jobs-search-results',
                '.scaffold-layout__list',
                '[class*="jobs-search-results"]',
                '[class*="scaffold-layout__list"]'
            ]
            
            job_list_container = None
            for selector in job_list_selectors:
                try:
                    job_list_container = await self.page.query_selector(selector)
                    if job_list_container:
                        # Verify it's actually scrollable
                        is_scrollable = await job_list_container.evaluate('''(element) => {
                            return element.scrollHeight > element.clientHeight;
                        }''')
                        if is_scrollable:
                            print(f"✓ Found scrollable job list container: {selector}")
                            break
                        else:
                            job_list_container = None
                except:
                    continue
            
            # Method 2: If no container found, find by looking for the parent of job cards
            if not job_list_container:
                print("   Trying to find container by job card parent...")
                try:
                    # Find a job card first
                    first_job = await self.page.query_selector('div.job-card-container, li.jobs-search-results__list-item')
                    if first_job:
                        # Find its scrollable parent
                        job_list_container = await first_job.evaluate_handle('''(element) => {
                            let parent = element.parentElement;
                            while (parent) {
                                if (parent.scrollHeight > parent.clientHeight && 
                                    getComputedStyle(parent).overflowY !== 'visible') {
                                    return parent;
                                }
                                parent = parent.parentElement;
                            }
                            return null;
                        }''')
                        
                        if job_list_container:
                            job_list_container = job_list_container.as_element()
                            print(f"✓ Found scrollable parent of job cards")
                except Exception as e:
                    print(f"   Could not find by parent: {e}")
            
            if job_list_container:
                # Scroll within the job list container
                previous_count = 0
                max_scrolls = 20
                scroll_attempts = 0
                no_change_count = 0
                
                while scroll_attempts < max_scrolls:
                    # Count current job cards
                    temp_cards = await self.page.query_selector_all('div.job-card-container, li.jobs-search-results__list-item')
                    current_count = len(temp_cards)
                    
                    print(f"   Scroll {scroll_attempts + 1}: {current_count} jobs visible")
                    
                    # Scroll down within the container
                    await job_list_container.evaluate('(element) => element.scrollTop += element.clientHeight')
                    await self.page.wait_for_timeout(2000)  # Wait for lazy load
                    
                    # Check if count changed
                    if current_count == previous_count:
                        no_change_count += 1
                        if no_change_count >= 3:  # If no change after 3 scrolls, we're done
                            print(f"✓ No more jobs loading after {no_change_count} attempts")
                            break
                    else:
                        no_change_count = 0
                    
                    previous_count = current_count
                    scroll_attempts += 1
                
                print(f"✓ Finished scrolling - total {current_count} jobs loaded")
            else:
                print("⚠ Could not find job list container")
                print("   Trying scroll-into-view method...")
                # Method 3: Scroll each visible job card into view to trigger lazy loading
                try:
                    for i in range(10):  # Try scrolling down multiple times
                        temp_cards = await self.page.query_selector_all('div.job-card-container, li.jobs-search-results__list-item')
                        if temp_cards:
                            last_card = temp_cards[-1]
                            await last_card.scroll_into_view_if_needed()
                            await self.page.wait_for_timeout(2000)
                            print(f"   Scroll {i + 1}: {len(temp_cards)} jobs visible")
                        else:
                            break
                    print(f"✓ Scroll-into-view complete")
                except Exception as e:
                    print(f"⚠ Scroll-into-view failed: {e}")
            
            # Debug: Take screenshot to see what's on the page
            if page_num == 1:
                screenshot_path = f"{config.OUTPUT_DIR}/debug_page.png"
                await self.page.screenshot(path=screenshot_path, full_page=True)
                print(f"📸 Debug screenshot saved to {screenshot_path}")
            
            # Try multiple selectors for job cards
            job_cards = []
            selectors = [
                'li .base-card',  # Old selector
                'ul.jobs-search__results-list li',  # Alternative 1
                'div.jobs-search-results__list-item',  # Alternative 2
                'div.job-card-container',  # Alternative 3
                'li.jobs-search-results__list-item',  # Alternative 4
            ]
            
            for selector in selectors:
                job_cards = await self.page.query_selector_all(selector)
                if job_cards:
                    print(f"✓ Found {len(job_cards)} job cards using selector: {selector}")
                    break
                else:
                    print(f"⚠ No results with selector: {selector}")
            
            if not job_cards:
                print("\n❌ No job cards found with any selector.")
                print("This might mean:")
                print("  - LinkedIn's page structure has changed")
                print("  - The search returned no results")
                print("  - LinkedIn is showing a CAPTCHA or blocking the request")
                print(f"\n📍 Current URL: {self.page.url}")
                print("Check the debug screenshot to see what's displayed.")
                break
            
            print(f"Found {len(job_cards)} job cards on this page")
            
            for i, job_card in enumerate(job_cards):
                if jobs_scraped >= config.MAX_JOBS_PER_SEARCH:
                    break
                
                # Scroll job card into view
                try:
                    await job_card.scroll_into_view_if_needed()
                    await self.page.wait_for_timeout(500)
                except:
                    pass
                
                # Extract basic job data
                job_data = await self.extract_job_data(job_card)
                
                if job_data:
                    # Debug: Show what was extracted
                    if job_data['title'] == "N/A" and job_data['company'] == "N/A":
                        print(f"  ⚠ Skipping job card {i+1}: Could not extract title or company")
                        continue
                    
                    print(f"  [{jobs_scraped + 1}] {job_data['title']} at {job_data['company']}")
                    print(f"      Location: {job_data['location']}")
                    print(f"      URL: {job_data['job_url'][:80]}..." if len(job_data['job_url']) > 80 else f"      URL: {job_data['job_url']}")
                    
                    if job_data['job_url'] == "N/A":
                        print(f"      ⚠ Warning: No job URL found, saving basic info only")
                        # Still save basic info even without URL
                        job_data['description'] = "N/A"
                        job_data['applicants'] = "N/A"
                        self.jobs_data.append(job_data)
                        jobs_scraped += 1
                        continue
                    
                    # Get detailed job information
                    print(f"      → Fetching details from job page...")
                    await asyncio.sleep(config.DELAY_BETWEEN_REQUESTS)
                    job_details = await self.get_job_details(job_data['job_url'], self.search_url)
                    job_data.update(job_details)
                    
                    self.jobs_data.append(job_data)
                    jobs_scraped += 1
                    
                    # Save after each job (updates same file)
                    self.save_data(show_message=False)
                    
                    # Show progress message every 5 jobs
                    if jobs_scraped % 5 == 0:
                        print(f"   💾 Progress saved: {jobs_scraped} jobs")
            
            # Try to navigate to next page
            if page_num < config.MAX_PAGES and jobs_scraped < config.MAX_JOBS_PER_SEARCH:
                try:
                    # Try multiple selectors for pagination
                    next_button = None
                    pagination_selectors = [
                        'button[aria-label="View next page"]',
                        'button[aria-label*="next"]',
                        'button.artdeco-pagination__button--next',
                        'li.artdeco-pagination__indicator--number.selected + li button',
                        'a[aria-label="View next page"]',
                        'a[aria-label*="next"]'
                    ]
                    
                    for selector in pagination_selectors:
                        next_button = await self.page.query_selector(selector)
                        if next_button:
                            print(f"✓ Found pagination button with: {selector}")
                            break
                    
                    if next_button:
                        # Check if button is disabled
                        is_disabled = await next_button.get_attribute('disabled')
                        aria_disabled = await next_button.get_attribute('aria-disabled')
                        
                        if is_disabled or aria_disabled == 'true':
                            print("✓ Reached last page (button disabled)")
                            break
                        
                        # Click and wait
                        await next_button.click()
                        print(f"→ Navigating to page {page_num + 1}...")
                        await self.page.wait_for_timeout(config.DELAY_BETWEEN_PAGES * 1000)
                        page_num += 1
                    else:
                        # Try URL-based pagination as fallback
                        current_url = self.page.url
                        if 'start=' in current_url:
                            # Increment the start parameter
                            import re
                            start_match = re.search(r'start=(\d+)', current_url)
                            if start_match:
                                current_start = int(start_match.group(1))
                                new_start = current_start + 25  # LinkedIn shows 25 jobs per page
                                new_url = re.sub(r'start=\d+', f'start={new_start}', current_url)
                            else:
                                new_url = f"{current_url}&start=25"
                        else:
                            # Add start parameter
                            separator = '&' if '?' in current_url else '?'
                            new_url = f"{current_url}{separator}start=25"
                        
                        print(f"→ Trying URL-based pagination: page {page_num + 1}")
                        await self.page.goto(new_url, wait_until='domcontentloaded', timeout=30000)
                        await self.page.wait_for_timeout(config.DELAY_BETWEEN_PAGES * 1000)
                        page_num += 1
                        
                except Exception as e:
                    error_msg = str(e)
                    if "closed" in error_msg.lower():
                        print(f"⚠ Browser/page was closed. Stopping scrape.")
                        break
                    print(f"⚠ Could not navigate to next page: {e}")
                    break
            else:
                if jobs_scraped >= config.MAX_JOBS_PER_SEARCH:
                    print(f"✓ Reached maximum jobs limit ({config.MAX_JOBS_PER_SEARCH})")
                if page_num >= config.MAX_PAGES:
                    print(f"✓ Reached maximum pages limit ({config.MAX_PAGES})")
                break
        
        print(f"\n✓ Scraping complete! Total jobs scraped: {jobs_scraped}")
    
    def save_data(self, show_message: bool = True):
        """Save scraped data to JSON file (updates single file)"""
        if not self.jobs_data:
            if show_message:
                print("No data to save")
            return
        
        with open(self.output_filename, 'w', encoding='utf-8') as f:
            json.dump(self.jobs_data, f, indent=2, ensure_ascii=False)
        
        if show_message:
            print(f"✓ Data saved to {self.output_filename} ({len(self.jobs_data)} jobs)")
    
    async def close(self):
        """Clean up resources"""
        try:
            if self.page:
                await self.page.close()
        except Exception as e:
            print(f"Warning: Error closing page: {e}")
        
        try:
            if self.context:
                await self.context.close()
        except Exception as e:
            print(f"Warning: Error closing context: {e}")
        
        try:
            if self.browser:
                await self.browser.close()
        except Exception as e:
            print(f"Warning: Error closing browser: {e}")
        
        # Small delay to allow cleanup
        await asyncio.sleep(0.5)
    
    async def run(self):
        """Main execution flow"""
        try:
            await self.initialize_browser()
            
            # Check login status
            login_ok = await self.check_login_status()
            if not login_ok:
                print("Login check failed, aborting.")
                return
            
            # Navigate to jobs search
            nav_ok = await self.navigate_to_jobs_search()
            if not nav_ok:
                print("Navigation failed, aborting.")
                return
            
            # Scrape jobs
            await self.scrape_jobs()
            
            # Final save with message
            print(f"\n{'='*50}")
            self.save_data(show_message=True)
            
        except Exception as e:
            print(f"\n❌ Error during scraping: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            await self.close()


def load_config(config_file: str = "jobs_config.json") -> Dict:
    """Load job search configuration from JSON file"""
    if not os.path.exists(config_file):
        print(f"❌ Config file '{config_file}' not found")
        print("Please create a jobs_config.json file with your search parameters.")
        print('Example: {"keyword": "Python Developer", "location": "New York, NY"}')
        return {}
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        keyword = data.get('keyword')
        location = data.get('location')
        
        if not keyword or not location:
            print("❌ Config file must contain 'keyword' and 'location' fields")
            return {}
        
        exact_match = data.get('exact_match', False)
        
        print(f"✓ Loaded config: '{keyword}' in '{location}' (exact_match: {exact_match})")
        return data
    
    except Exception as e:
        print(f"❌ Error loading config file: {e}")
        return {}


async def main():
    # Load configuration from JSON file
    config_data = load_config()
    
    if not config_data:
        print("\n❌ Cannot proceed without valid configuration.")
        print("Please check your jobs_config.json file.")
        return
    
    keyword = config_data['keyword']
    location = config_data['location']
    exact_match = config_data.get('exact_match', False)
    
    # Run the scraper
    scraper = LinkedInJobScraper(keyword, location, exact_match)
    await scraper.run()


if __name__ == "__main__":
    asyncio.run(main())

