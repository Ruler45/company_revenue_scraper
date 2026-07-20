# Company Revenue Scraper

This project scrapes company revenue data from CompaniesMarketCap using Selenium and Chrome. It is designed to process a list of companies, resume from the last successful scrape, and save results as CSV files.

## What it does

The repository contains two related scripts:

- `find_links.py` – discovers company pages and exports a list of companies with their ranks, names, links, revenue, and country.
- `revenue_scraper.py` – opens each company link, extracts annual revenue values, and writes the results to CSV.

## Project structure

- `revenue_scraper.py` – main scraper that reads company links and stores revenue data.
- `find_links.py` – helper script for building the initial company list.
- `requirements.txt` – Python dependencies.
- `setup.sh` – installs Chrome, ChromeDriver, Python dependencies, and prepares a virtual environment.
- `systemd/revenue-scraper.service` – optional systemd service configuration.
- `data/` – input and output data files such as `Company.csv`, `revenue.csv`, and checkpoint files.
- `logs/` – scraper and service logs.

## Requirements

- Python 3
- Google Chrome
- ChromeDriver
- A working internet connection

## Setup

1. Clone the repository.
2. Install the required system packages and browser dependencies:

   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```

3. Activate the virtual environment:

   ```bash
   source .venv/bin/activate
   ```

4. Make sure the input CSV exists in `data/Company.csv` with the following columns:

   - `Rank`
   - `Company`
   - `Link`

## Usage

Run the scraper:

```bash
python revenue_scraper.py
```

The scraper will:

- read companies from `data/Company.csv`
- resume from the last saved rank in `data/last_rank.txt`
- write successful results to `data/revenue.csv`
- log failed companies in `data/failed_companies.csv`

## Output files

- `data/revenue.csv` – scraped revenue data by company.
- `data/failed_companies.csv` – companies that failed during scraping.
- `data/last_rank.txt` – checkpoint for resuming the run.
- `logs/scrape.log` – detailed scraper logs.

## Notes

- The scraper runs in headless Chrome mode.
- It retries failed requests a few times before logging the company as failed.
- The systemd service file is included for running the scraper as a background service on Linux systems.

## License

This project is provided as-is for personal or internal use.
