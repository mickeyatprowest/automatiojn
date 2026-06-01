import os
import sys
import json
import logging
import pandas as pd
from playwright.sync_api import sync_playwright

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

BASE_URL = "https://camslink.com"


def get_credentials():
    username = os.environ.get("SPECTUS_USERNAME")
    password = os.environ.get("SPECTUS_PASSWORD")

    if not username or not password:
        logger.error("Missing credentials. Set SPECTUS_USERNAME and SPECTUS_PASSWORD environment variables.")
        sys.exit(1)

    return username, password


def login(page, username, password):
    logger.info("Navigating to login page...")
    page.goto(BASE_URL)

    logger.info("Logging in...")
    page.fill('input[name="UserName"], input[id="UserName"], input[type="text"]', username)
    page.fill('input[name="Password"], input[id="Password"], input[type="password"]', password)
    page.click('input[type="submit"], button[type="submit"]')

    page.wait_for_load_state("networkidle")

    if "login" in page.url.lower():
        logger.error("Login failed - still on login page")
        sys.exit(1)

    logger.info("Login successful")


def fetch_all_assets(page):
    logger.info("Fetching assets...")

    all_assets = []
    page_size = 500
    start = 0

    # Get first page to determine total records
    response = page.request.get(
        f"{BASE_URL}/BureauAssets/GetAllAssetsPage",
        params={
            "iDisplayStart": start,
            "iDisplayLength": page_size,
            "sEcho": 1
        }
    )

    data = response.json()
    total_records = data["iTotalRecords"]
    all_assets.extend(data["aaData"])
    logger.info(f"Total records: {total_records}")

    # Fetch remaining pages
    while len(all_assets) < total_records:
        start += page_size
        logger.info(f"Fetching records {start} to {start + page_size}...")

        response = page.request.get(
            f"{BASE_URL}/BureauAssets/GetAllAssetsPage",
            params={
                "iDisplayStart": start,
                "iDisplayLength": page_size,
                "sEcho": 1
            }
        )

        data = response.json()
        all_assets.extend(data["aaData"])

    logger.info(f"Retrieved {len(all_assets)} assets")
    return all_assets


def export_to_csv(assets, output_path="spectus_assets.csv"):
    df = pd.DataFrame(assets)

    # Remove HTML/internal columns
    columns_to_drop = ["RadioButton", "AccessUrl"]
    df = df.drop(columns=[c for c in columns_to_drop if c in df.columns])

    df.to_csv(output_path, index=False)
    logger.info(f"Exported to {output_path}")
    return df


def main():
    try:
        username, password = get_credentials()

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()

            login(page, username, password)
            assets = fetch_all_assets(page)
            df = export_to_csv(assets)

            browser.close()

        print(f"Exported {len(df)} assets")

    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
