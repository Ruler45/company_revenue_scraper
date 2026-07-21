from playwright.sync_api import sync_playwright
import csv
import logging
import os
import random
import time
import traceback

from selenium import webdriver
from selenium.common.exceptions import (
    TimeoutException,
    WebDriverException,
    NoSuchElementException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


DATA_DIR = os.getenv("DATA_DIR", "./data")

CHECKPOINT_FILE = os.path.join(DATA_DIR, "last_rank.txt")
OUTPUT_FILE = os.path.join(DATA_DIR, "revenue.csv")
FAILED_FILE = os.path.join(DATA_DIR, "failed_companies.csv")
INPUT_FILE = os.path.join(DATA_DIR, "Company.csv")

RETRIES = 3
RESTART_BROWSER_EVERY = 100


playwright = None
browser = None
page = None



# ---------------- LOGGING ---------------- #

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("logs/scrape.log"),
        logging.StreamHandler()
    ]
)


# ---------------- DRIVER ---------------- #



def create_browser():
    global playwright, browser, page

    playwright = sync_playwright().start()

    browser = playwright.chromium.launch(
        headless=True,
        args=[
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-gpu",
            "--disable-extensions",
        ],
    )

    page = browser.new_page(
        viewport={"width": 1920, "height": 1080}
    )

    page.set_default_timeout(30000)

    return browser, page

def close_browser():
    global playwright, browser

    try:
        browser.close()
    except:
        pass

    try:
        playwright.stop()
    except:
        pass

# ---------------- CHECKPOINT ---------------- #

def get_last_rank():
    if not os.path.exists(CHECKPOINT_FILE):
        return 0

    try:
        with open(CHECKPOINT_FILE) as f:
            return int(f.read().strip())
    except:
        return 0


def save_last_rank(rank):
    with open(CHECKPOINT_FILE, "w") as f:
        f.write(str(rank))


# ---------------- INPUT ---------------- #

def get_company_links(file_path):

    companies = []

    with open(file_path, encoding="utf-8", errors="ignore") as file:

        reader = csv.DictReader(file)

        for row in reader:

            companies.append(
                {
                    "rank": int(row["Rank"]),
                    "company": row["Company"],
                    "link": row["Link"]
                }
            )

    return companies


# ---------------- OUTPUT ---------------- #

def append_to_csv(company, revenue):

    file_exists = os.path.exists(OUTPUT_FILE)

    with open(OUTPUT_FILE, "a", newline="", encoding="utf-8") as f:

        writer = csv.writer(f)

        if not file_exists:

            writer.writerow([
                "Company",
                "2026",
                "2025",
                "2024",
                "2023",
                "2022",
                "2021",
                "2020"
            ])

        writer.writerow([
            company,
            revenue.get("2026", ""),
            revenue.get("2025", ""),
            revenue.get("2024", ""),
            revenue.get("2023", ""),
            revenue.get("2022", ""),
            revenue.get("2021", ""),
            revenue.get("2020", "")
        ])


def log_failed(rank, company, link, error):

    exists = os.path.exists(FAILED_FILE)

    with open(FAILED_FILE, "a", newline="", encoding="utf-8") as f:

        writer = csv.writer(f)

        if not exists:
            writer.writerow([
                "Rank",
                "Company",
                "Link",
                "Error"
            ])

        writer.writerow([
            rank,
            company,
            link,
            str(error)
        ])


# ---------------- SCRAPER ---------------- #    
    
def get_revenue_data(page, url):

    for attempt in range(RETRIES):

        try:

            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            page.wait_for_selector("table")

            rows = page.locator("table tr").all()

            revenue = {}

            for row in rows:

                cols = row.locator("td").all()

                if len(cols) < 2:
                    continue

                year = cols[0].inner_text().split()[0]

                revenue[year] = cols[1].inner_text().strip()

                if year == "2020":
                    break

            if len(revenue) < 3:
                raise Exception("Incomplete revenue table")

            return revenue

        except Exception:

            if attempt == RETRIES - 1:
                raise

            sleep = 2 ** attempt

            logging.warning(
                "Retry %d after %d seconds",
                attempt + 1,
                sleep
            )

            time.sleep(sleep)
            

def main():

    companies = get_company_links(INPUT_FILE)

    last_rank = get_last_rank()

    logging.info("Resuming after rank %d", last_rank)

    browser, page = create_browser()

    scraped = 0

    try:

        for company in companies:

            rank = company["rank"]

            if rank <= last_rank:
                continue

            try:

                logging.info("[%d] %s", rank, company["company"])

                revenue = get_revenue_data(
                    page,
                    company["link"]
                )

                append_to_csv(
                    company["company"],
                    revenue
                )

                save_last_rank(rank)

                scraped += 1

                if scraped % RESTART_BROWSER_EVERY == 0:

                    logging.info("Restarting browser")

                    close_browser()

                    browser, page = create_browser()

                time.sleep(random.uniform(1, 3))

            except Exception as e:

                logging.exception(
                    "Failed company rank %d",
                    rank
                )

                log_failed(
                    rank,
                    company["company"],
                    company["link"],
                    e
                )

                close_browser()

                browser, page = create_browser()

        logging.info("Finished.")

    finally:

        close_browser()
        
        
if __name__ == "__main__":
    main()