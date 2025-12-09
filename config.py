import os

# Scraping Configuration
MAX_JOBS_PER_SEARCH = 999999  # Maximum number of jobs to scrape (set very high for unlimited)
MAX_PAGES = 999  # Maximum number of pages to navigate (set very high for unlimited)
DELAY_BETWEEN_REQUESTS = 2  # Seconds to wait between requests
DELAY_BETWEEN_PAGES = 3  # Seconds to wait between page navigations

# File paths
SESSION_FILE = "linkedin_session.json"
OUTPUT_DIR = "output"

# Browser Configuration
HEADLESS = False  # Set to True to run without visible browser
BROWSER_TIMEOUT = 60000  # Milliseconds (60 seconds)
JOB_DETAIL_TIMEOUT = 45000  # Milliseconds (45 seconds) - timeout for loading job detail pages

# LinkedIn URLs
LINKEDIN_LOGIN_URL = "https://www.linkedin.com/login"
LINKEDIN_JOBS_URL = "https://www.linkedin.com/jobs/search/"

