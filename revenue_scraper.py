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

def create_driver():
    options = Options()

    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-infobars")

    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(45)

    return driver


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

def get_revenue_data(driver, url):

    for attempt in range(RETRIES):

        try:

            driver.get(url)

            table = WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.TAG_NAME, "table"))
            )

            rows = table.find_elements(By.TAG_NAME, "tr")

            revenue = {}

            for row in rows:

                tds = row.find_elements(By.TAG_NAME, "td")

                if len(tds) < 2:
                    continue

                year = tds[0].text.split()[0]

                revenue[year] = tds[1].text.strip()

                if year == "2020":
                    break

            if len(revenue) < 3:
                raise Exception("Incomplete revenue table")

            driver.get("about:blank")

            return revenue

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


# ---------------- MAIN ---------------- #

def main():

    companies = get_company_links(INPUT_FILE)

    last_rank = get_last_rank()

    logging.info("Resuming after rank %d", last_rank)

    driver = create_driver()

    scraped = 0

    try:

        for company in companies:

            rank = company["rank"]

            if rank <= last_rank:
                continue

            try:

                logging.info(
                    "[%d] %s",
                    rank,
                    company["company"]
                )

                revenue = get_revenue_data(
                    driver,
                    company["link"]
                )

                append_to_csv(
                    company["company"],
                    revenue
                )

                save_last_rank(rank)

                scraped += 1

                if scraped % RESTART_BROWSER_EVERY == 0:

                    logging.info("Restarting Chrome...")

                    driver.quit()

                    driver = create_driver()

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

                try:
                    driver.quit()
                except:
                    pass

                driver = create_driver()

        logging.info("Finished scraping all companies.")

    finally:

        try:
            driver.quit()
        except:
            pass


if __name__ == "__main__":
    main()