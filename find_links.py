import csv
from selenium.webdriver.common.by import By
import os
from selenium import webdriver

CHECKPOINT_FILE = "last_page.txt"
BASE_URL = "https://companiesmarketcap.com/largest-companies-by-revenue/"
LAST_PAGE = 110
OUTPUT_FILE = "revenue.csv"


def find_links(driver, url, company_dict):
    driver.get(url)

    rows = driver.find_element(By.TAG_NAME, "table").find_elements(By.TAG_NAME, "tr")
    cnt=0

    for row in rows:
        td = row.find_elements(By.TAG_NAME, "td")

        if len(td) > 2:
            rank = td[1].text.strip()
            anchor = td[2].find_element(By.TAG_NAME, "a")
            company_name = anchor.find_element(By.TAG_NAME, "div").text.strip()
            company_link = anchor.get_attribute("href")
            revenue = td[3].text.strip()
            country = td[7].text.strip()
            if cnt<1:
                print(f"Rank: {rank}, Company: {company_name}, Link: {company_link}, Revenue: {revenue}, Country: {country}")
                cnt += 1

            company_dict[rank] = {
                "name": company_name,
                "link": company_link,
                "revenue": revenue,
                "country": country
            }


def append_to_csv(filename, company_dict):
    """
    Appends scraped data to CSV.
    Creates header only if file is empty.
    """
    with open(filename, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        if f.tell() == 0:
            writer.writerow(["Rank", "Company", "Link", "Revenue", "Country"])

        for rank, details in company_dict.items():
            writer.writerow([rank, details["name"], details["link"], details["revenue"], details["country"]])


def get_start_page():
    """Returns the page to start scraping from."""
    if not os.path.exists(CHECKPOINT_FILE):
        return 1

    try:
        with open(CHECKPOINT_FILE, "r") as f:
            last_page = int(f.read().strip())
            return last_page + 1  # Resume from next page
    except:
        return 1


def save_last_page(page):
    """Saves the last successfully scraped page."""
    with open(CHECKPOINT_FILE, "w") as f:
        f.write(str(page))
        

def main():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")  # Run in background
    driver = webdriver.Chrome(options=options)

    start_page = get_start_page()
    last_page_scraped = start_page - 1

    print(f"Resuming from page {start_page}")

    try:
        for page in range(start_page, LAST_PAGE + 1):

            if page == 1:
                url = BASE_URL
            else:
                url = f"{BASE_URL}page/{page}"

            print(f"\n========== Scraping Page {page} ==========")

            page_data = {}

            find_links(driver, url, page_data)

            append_to_csv(OUTPUT_FILE, page_data)

            save_last_page(page)  # Save checkpoint immediately

            last_page_scraped = page

            print(f"✓ Page {page} completed")

    except Exception as e:
        print("\nAn error occurred!")
        print(e)
        print(f"Last successfully scraped page: {last_page_scraped}")

    finally:
        driver.quit()
        print("Browser closed.")
        

if __name__ == "__main__":
    main()