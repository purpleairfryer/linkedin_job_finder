# LinkedIn Job Scraper

A Python-based web scraper using Playwright to extract job listings from LinkedIn based on keyword and location parameters.

> ⚠️ **Important**: This tool is designed for **personal, educational use only**. See [Legal Considerations](#️-legal-and-ethical-considerations) before using.

## Table of Contents

- [Features](#features)
- [Installation](#installation)
- [Usage](#usage)
  - [Configure Your Search](#configure-your-search)
  - [First Time Setup](#first-time-setup-login)
  - [Subsequent Runs](#subsequent-runs)
- [Configuration](#configuration)
- [Output Format](#output-format)
- [Extracted Data Fields](#extracted-data-fields)
- [Troubleshooting](#troubleshooting)
- [Important Notes](#important-notes)
  - [Legal and Ethical Considerations](#️-legal-and-ethical-considerations)
  - [Limitations & Challenges](#limitations--challenges)
- [Project Structure](#project-structure)
- [Advanced Usage](#advanced-usage)
- [FAQ](#frequently-asked-questions-faq)
- [Support](#support)
- [Version History](#version-history)
- [Disclaimer](#disclaimer)

## Features

- 🔐 **Session Persistence**: Login once manually, session saved for future runs
- 🔍 **Flexible Search**: Search by any keyword and location with exact match support
- 📊 **Comprehensive Data Extraction**: Captures job title, company, location, description, applicants, posted date, and more
- 📄 **JSON Output**: Saves results in well-structured JSON format
- 🔄 **Pagination Support**: Automatically navigates through multiple pages of results
- 💾 **Incremental Saving**: Saves progress after each job to prevent data loss
- ⚡ **Smart Delays**: Built-in delays to avoid rate limiting and detection
- 🛡️ **Error Handling**: Robust error handling with detailed logging
- 🌐 **Multi-language Support**: Works with LinkedIn in different languages (English, Vietnamese, etc.)

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package installer)

### Setup Steps

1. **Clone or download this project**

2. **Install Python dependencies**:
```bash
pip install -r requirements.txt
```

3. **Install Playwright browsers**:
```bash
playwright install chromium
```

## Usage

### Configure Your Search

Edit `jobs_config.json` to set your search parameters:

```json
{
  "keyword": "Python Developer",
  "location": "New York, NY",
  "exact_match": false
}
```

- **keyword**: Job title or search term (e.g., "Python Developer", "Data Scientist", "Software Engineer")
- **location**: Geographic location (e.g., "New York, NY", "Remote", "San Francisco, CA", "London, UK")
- **exact_match** (optional): Set to `true` to search for exact keyword match (wraps keyword in quotes)

### First Time Setup (Login)

On your first run, you'll need to log in to LinkedIn manually:

```bash
python linkedin_scraper.py
```

1. A browser window will open
2. Log in to LinkedIn when prompted
3. After successful login, press ENTER in the terminal
4. Your session will be saved to `linkedin_session.json`

### Subsequent Runs

Once logged in, simply run:

```bash
python linkedin_scraper.py
```

The scraper will read the keyword and location from `jobs_config.json` and start scraping automatically.

To search for different jobs, just update the `jobs_config.json` file and run again.

## Configuration

### Job Search Configuration (`jobs_config.json`)

Define your job search in the `jobs_config.json` file:

```json
{
  "keyword": "Python Developer",
  "location": "New York, NY",
  "exact_match": false
}
```

- **keyword**: Job search term (e.g., "Data Scientist", "Software Engineer", "Investment")
- **location**: Geographic location or "Remote" (e.g., "San Francisco, CA", "London, UK", "Vietnam")
- **exact_match**: Boolean flag for exact phrase matching (default: false)
  - `true`: Searches for exact phrase "Python Developer"
  - `false`: Searches for Python OR Developer

### Scraper Behavior (`config.py`)

Edit `config.py` to customize scraper behavior:

| Setting | Default | Description |
|---------|---------|-------------|
| `MAX_JOBS_PER_SEARCH` | 999999 | Maximum number of jobs to scrape per search (effectively unlimited) |
| `MAX_PAGES` | 999 | Maximum number of pages to navigate (effectively unlimited) |
| `DELAY_BETWEEN_REQUESTS` | 2 seconds | Delay between individual job detail requests |
| `DELAY_BETWEEN_PAGES` | 3 seconds | Delay between page navigations |
| `HEADLESS` | False | Run browser in headless mode (no visible window) |
| `BROWSER_TIMEOUT` | 60000ms | General browser timeout (60 seconds) |
| `JOB_DETAIL_TIMEOUT` | 45000ms | Timeout for loading job detail pages (45 seconds) |
| `SESSION_FILE` | linkedin_session.json | Path to session storage file |
| `OUTPUT_DIR` | output | Directory for saving scraped data |

**Note**: The default configuration is set to scrape unlimited jobs. For faster, more responsible scraping, consider setting:
- `MAX_JOBS_PER_SEARCH = 50` (scrape first 50 jobs)
- `MAX_PAGES = 5` (scrape first 5 pages)

## Output Format

Scraped data is saved as JSON in the `output/` directory with the following naming convention:

```
linkedin_jobs_<keyword>_<location>.json
```

**Note**: The scraper updates the same file for each search (no timestamp). Each run overwrites the previous data for the same keyword/location combination.

### Example Output Structure

```json
[
  {
    "title": "Senior Python Developer",
    "company": "Tech Company Inc.",
    "location": "New York, NY",
    "job_url": "https://www.linkedin.com/jobs/view/123456789",
    "job_id": "123456789",
    "posted_date": "2 days ago",
    "scraped_at": "2024-12-09T10:30:00.123456",
    "search_keyword": "Python Developer",
    "search_location": "New York, NY",
    "description": "We are looking for an experienced Python developer...",
    "applicants": "50 people clicked apply"
  }
]
```

**Note**: Not all fields are always available. Missing or unavailable data will be marked as `"N/A"`.

## Extracted Data Fields

### Basic Information (from search results)
- **title**: Job title (e.g., "Senior Python Developer")
- **company**: Company name (e.g., "Tech Company Inc.")
- **location**: Job location (e.g., "New York, NY" or "Remote")
- **job_url**: Direct link to LinkedIn job posting
- **job_id**: Unique LinkedIn job ID extracted from URL

### Detailed Information (from job page)
- **posted_date**: When the job was posted (e.g., "2 days ago", "1 week ago")
- **description**: Full job description text
- **applicants**: Number of applicants or application activity (e.g., "50 people clicked apply", "Be among the first 25 applicants")

### Metadata
- **scraped_at**: ISO timestamp when data was scraped
- **search_keyword**: The search keyword used to find this job
- **search_location**: The search location used to find this job

**Availability Notes**:
- All fields may show `"N/A"` if data is not available or could not be extracted
- Posted date may be in relative format ("2 days ago") or in local language
- Applicants field format varies based on LinkedIn's display
- Description requires visiting the job detail page (adds delay per job)

## Troubleshooting

### Session Expired

If you see login prompts again, your session may have expired. Simply:
1. Delete `linkedin_session.json`
2. Run the scraper again and complete manual login

### No Jobs Found

- Verify your keyword and location are spelled correctly
- Try broader search terms
- Check if LinkedIn's page structure has changed (selectors may need updating)

### Rate Limiting / Blocked

If LinkedIn blocks your requests:
- Increase delays in `config.py`
- Run scraper less frequently
- Use smaller `MAX_JOBS_PER_SEARCH` values

### Browser Not Launching

If the browser doesn't open:
```bash
playwright install chromium --force
```

## Important Notes

### ⚠️ Legal and Ethical Considerations

#### Terms of Service Compliance

- **LinkedIn TOS Violation**: Automated scraping violates [LinkedIn's User Agreement](https://www.linkedin.com/legal/user-agreement) Section 8.2
- **Risk of Account Ban**: Your LinkedIn account may be permanently suspended
- **Legal Risks**: LinkedIn has pursued legal action against scrapers (see hiQ Labs case)
- **Not for Commercial Use**: Do not use scraped data for commercial purposes

#### Intended Use

- **Educational & Research Only**: This tool is for learning about web scraping technologies
- **Personal Use**: Use only for your own job search, not to redistribute data
- **Small Scale**: Keep scraping minimal (dozens of jobs, not thousands)
- **Respect Rate Limits**: Use the built-in delays and don't run frequently

#### Data Privacy & Ethics

- **GDPR/CCPA Compliance**: Personal data in job postings may be protected
- **No Public Redistribution**: Don't publish or sell scraped data
- **Respect Privacy**: Job postings contain company and sometimes recruiter information
- **Secure Storage**: If storing data locally, ensure it's encrypted and secure

#### Responsible Scraping Practices

✅ **DO:**
- Use for personal job search analysis only
- Run infrequently (once per day max)
- Use delays between requests (configured in `config.py`)
- Stop if you receive warnings or CAPTCHAs
- Delete session file if asked to re-authenticate

❌ **DON'T:**
- Run continuously or at high frequency
- Share scraped data publicly
- Create a public web service using this scraper
- Use multiple accounts to scrape more data
- Circumvent LinkedIn's anti-scraping measures
- Use for recruiting/lead generation without permission

#### Alternative Legal Options

If you need job data at scale or for commercial use:
1. Apply for [LinkedIn Partner Program](https://developer.linkedin.com/)
2. Use legal job APIs (see [Legal Alternatives](#-legal-alternatives-for-public-web-apps) section)
3. Contact LinkedIn about official data partnerships

### Limitations & Challenges

#### Technical Limitations

- **HTML Structure Changes**: LinkedIn updates their website frequently, breaking selectors
- **Rate Limiting**: Excessive requests trigger anti-bot measures
- **CAPTCHA Challenges**: LinkedIn may require human verification
- **Session Expiry**: Login sessions expire, requiring manual re-authentication
- **Dynamic Content**: Some job details only load with specific user interactions
- **Incomplete Data**: Not all fields are always available (salary, benefits, etc.)

#### Account & Access Risks

- **Account Suspension**: Risk of temporary or permanent LinkedIn ban
- **IP Blocking**: Your IP address may be blocked temporarily or permanently
- **Access Restrictions**: LinkedIn may require phone verification or other checks
- **Premium Features**: Some data only available to LinkedIn Premium users

#### Maintenance Requirements

- **Regular Updates Needed**: Selectors need frequent updates as LinkedIn changes
- **Testing Required**: Each LinkedIn update may require debugging
- **Language Variations**: Different locales have different HTML structures
- **Mobile vs Desktop**: LinkedIn's mobile and desktop versions differ

## Project Structure

```
job_agent/
├── linkedin_scraper.py      # Main scraper script with LinkedInJobScraper class
├── config.py                # Configuration settings (timeouts, delays, limits)
├── jobs_config.json         # Job search parameters (keyword, location, exact_match)
├── requirements.txt         # Python dependencies (playwright, python-dotenv)
├── README.md               # This documentation file
├── linkedin_session.json   # Session data (auto-created after first login)
└── output/                 # Scraped data output directory
    ├── linkedin_jobs_<keyword>_<location>.json
    └── debug_page.png      # Debug screenshot (created on first page)
```

## Advanced Usage

### Running in Headless Mode

To run without a visible browser window, edit `config.py`:

```python
HEADLESS = True
```

### Scraping Multiple Searches

To scrape multiple job searches, create a simple script:

**Windows (PowerShell):**
```powershell
# search1.ps1
$searches = @(
    @{keyword="Python Developer"; location="New York, NY"},
    @{keyword="Data Scientist"; location="San Francisco, CA"},
    @{keyword="Software Engineer"; location="Remote"}
)

foreach ($search in $searches) {
    # Update config file
    @{keyword=$search.keyword; location=$search.location} | ConvertTo-Json | Out-File jobs_config.json
    # Run scraper
    python linkedin_scraper.py
    Start-Sleep -Seconds 5
}
```

**Linux/Mac (Bash):**
```bash
#!/bin/bash
# search.sh

searches=(
    "Python Developer|New York, NY"
    "Data Scientist|San Francisco, CA"
    "Software Engineer|Remote"
)

for search in "${searches[@]}"; do
    IFS='|' read -r keyword location <<< "$search"
    echo "{\"keyword\": \"$keyword\", \"location\": \"$location\"}" > jobs_config.json
    python linkedin_scraper.py
    sleep 5
done
```

### Processing Output Data

Example Python script to analyze results:

```python
import json
import glob

# Load all scraped JSON files
files = glob.glob('output/linkedin_jobs_*.json')

all_jobs = []
for file in files:
    with open(file, 'r') as f:
        all_jobs.extend(json.load(f))

# Analyze data
print(f"Total jobs: {len(all_jobs)}")
companies = [job['company'] for job in all_jobs]
print(f"Top companies: {Counter(companies).most_common(5)}")
```

## Frequently Asked Questions (FAQ)

### General Questions

**Q: Is this legal to use?**
A: Scraping LinkedIn violates their Terms of Service. This tool is for educational purposes only. Use at your own risk for personal, non-commercial purposes only.

**Q: Will my LinkedIn account get banned?**
A: There's a risk. To minimize it: scrape infrequently, use reasonable delays, keep scrape volume low, and stop if you receive warnings.

**Q: Can I scrape thousands of jobs?**
A: Technically yes (default config is unlimited), but this significantly increases ban risk. Recommended: limit to 50-100 jobs per run.

### Technical Questions

**Q: Why is the browser visible? Can I hide it?**
A: Set `HEADLESS = True` in `config.py` to run without a visible browser window.

**Q: How do I scrape multiple job searches?**
A: See the [Scraping Multiple Searches](#scraping-multiple-searches) section for scripts that automate this.

**Q: What if LinkedIn changes their website?**
A: The scraper may break. You'll need to update the CSS selectors in `linkedin_scraper.py`. Check for updates or fix manually.

**Q: Why are some fields showing "N/A"?**
A: LinkedIn may not display all information for every job, or the scraper couldn't locate the data with current selectors.

**Q: How do I increase scraping speed?**
A: Reduce delays in `config.py`, but this increases detection risk. Not recommended.

**Q: Can this scrape jobs from other sites?**
A: No, it's LinkedIn-specific. You'd need to write separate scrapers for other job sites.

### Troubleshooting

**Q: Browser keeps asking me to log in**
A: Your session expired. Delete `linkedin_session.json` and run again to re-authenticate.

**Q: Getting "No job cards found" error**
A: LinkedIn may have changed their HTML structure, or you're being blocked. Check `output/debug_page.png` to see what loaded.

**Q: Scraper is very slow**
A: It's intentionally slow (delays) to avoid detection. Each job requires visiting a detail page. Scraping 50 jobs may take 10-15 minutes.

**Q: Getting CAPTCHA challenges**
A: LinkedIn detected automation. Wait several hours/days before trying again. Reduce scraping frequency and volume.

**Q: "Playwright not found" error**
A: Run `playwright install chromium` to install the browser.

### Data & Output

**Q: Where is the scraped data saved?**
A: In the `output/` directory as JSON files: `linkedin_jobs_<keyword>_<location>.json`

**Q: Does each run create a new file?**
A: No, it overwrites the same file for the same keyword/location combination. Rename or move files to preserve multiple runs.

**Q: How do I export to CSV or Excel?**
A: Use Python's pandas library:
```python
import pandas as pd
import json

with open('output/linkedin_jobs_Python_NewYork.json', 'r') as f:
    data = json.load(f)

df = pd.DataFrame(data)
df.to_csv('jobs.csv', index=False)
df.to_excel('jobs.xlsx', index=False)
```

**Q: Can I scrape in languages other than English?**
A: Yes, the scraper supports multi-language LinkedIn (Vietnamese, Spanish, etc.). Set your LinkedIn language preference before scraping.

## Support

For issues, questions, or contributions, please refer to the project repository or documentation.

**Remember**: This tool is for educational purposes. Always comply with applicable laws and terms of service.

## Contributing

Contributions are welcome for:
- Updating broken selectors when LinkedIn changes
- Adding new features (filters, sorting, etc.)
- Improving error handling and reliability
- Documentation improvements
- Bug fixes

**Please note**: Contributions should maintain the tool's educational purpose and not encourage Terms of Service violations.

## License

This project is provided for **educational purposes only**. No warranty or liability is provided.

## Disclaimer

⚠️ **IMPORTANT DISCLAIMER** ⚠️

This tool is provided **FOR EDUCATIONAL AND RESEARCH PURPOSES ONLY**.

- **Terms of Service**: Using this tool violates LinkedIn's Terms of Service
- **No Warranty**: This software is provided "AS IS" without warranty of any kind
- **User Responsibility**: Users are solely responsible for compliance with applicable laws and terms of service
- **Account Risk**: Use may result in account suspension or legal consequences
- **Not for Commercial Use**: Do not use this tool for commercial purposes
- **Data Privacy**: Handle any scraped data in compliance with privacy regulations

**The authors and contributors are not responsible for any misuse of this tool or any consequences of its use.**

For legal, at-scale job data access, please use:
- LinkedIn's official APIs (requires partnership)
- Legal job aggregator APIs (Adzuna, JSearch, etc.)
- Official job board feeds and APIs

**USE AT YOUR OWN RISK**

---

*Last Updated: December 2025*

