
"""
Swiver API extraction script
-----------------------------
Uses a two-step API extraction process:
1. LIST webservice: collects IDs for a resource.
2. DETAIL webservice: retrieves full records for each ID.

Records are saved as one JSON object per line in JSONL files.
"""

import os
import requests
import json
import time
from dotenv import load_dotenv

# ---------- CONFIG ----------

load_dotenv()

TOKEN = os.getenv("SWIVER_API_TOKEN")

if not TOKEN:
    raise ValueError(
        "SWIVER_API_TOKEN is missing. Add it to your local .env file."
    )

HEADERS = {
    "X-AUTH-TOKEN": TOKEN,
    "User-Agent": "PythonRequests/Portfolio",
    "Accept": "application/json",
    "Connection": "close",
}

BASE_URL = "https://sandbox-server.swiver.io/open_api"
OUTPUT_FOLDER = "."


# ---------- WEBSERVICE 1: LIST ----------

def get_all_ids(resource, page_size=50):
    ids = []
    offset = 0

    while True:
        url = f"{BASE_URL}/{resource}/?limit={page_size}&offset={offset}"

        try:
            response = requests.get(
                url,
                headers=HEADERS,
                timeout=15
            )
            response.raise_for_status()
            data = response.json()

        except requests.RequestException as error:
            print(f"Error retrieving {resource}: {error}")
            break

        items = data if isinstance(data, list) else data.get("rows", [])

        if not items:
            break

        for item in items:
            if "id" in item:
                ids.append(item["id"])

        print(f"Page at offset {offset}: got {len(items)} items")

        offset += page_size
        time.sleep(1.5)

    return ids


# ---------- WEBSERVICE 2: DETAIL ----------

def get_details_and_save(resource, ids, output_filename):
    path = os.path.join(OUTPUT_FOLDER, output_filename)
    saved = 0

    with open(path, "w", encoding="utf-8") as file:
        for item_id in ids:
            url = f"{BASE_URL}/{resource}/{item_id}"
            response = None

            for attempt in range(4):
                try:
                    response = requests.get(
                        url,
                        headers=HEADERS,
                        timeout=15
                    )

                    if response.status_code == 404 and "No route found" in response.text:
                        print(
                            f"Resource unavailable for {resource} "
                            f"id={item_id}, retry {attempt + 1}/4"
                        )
                        time.sleep(5)
                        continue

                    break

                except requests.exceptions.ConnectionError:
                    print(
                        f"Connection error for {resource} "
                        f"id={item_id}, retry {attempt + 1}/4"
                    )
                    time.sleep(3)

            if response is None:
                print(f"Could not retrieve {resource} id={item_id}")
                continue

            if response.status_code == 200:
                try:
                    record = response.json()
                    file.write(json.dumps(record, ensure_ascii=False) + "\n")
                    saved += 1
                    print(f"Saved {resource} id={item_id}")

                except ValueError:
                    print(f"Invalid JSON for {resource} id={item_id}")

            else:
                print(
                    f"Skipped {resource} id={item_id}: "
                    f"status {response.status_code}"
                )

            time.sleep(1.5)

    print(f"Saved {saved} {resource} records to {path}\n")


# ---------- CUSTOMERS ----------

print("=== CUSTOMERS ===")
customer_ids = get_all_ids("customers")
print(f"Found {len(customer_ids)} customer IDs")
get_details_and_save("customers", customer_ids, "customers.jsonl")


# ---------- PRODUCTS ----------

print("=== PRODUCTS ===")
product_ids = get_all_ids("products")
print(f"Found {len(product_ids)} product IDs")
get_details_and_save("products", product_ids, "products.jsonl")


# ---------- SUPPLIERS ----------

print("=== SUPPLIERS ===")
supplier_ids = get_all_ids("suppliers")
print(f"Found {len(supplier_ids)} supplier IDs")
get_details_and_save("suppliers", supplier_ids, "suppliers.jsonl")


# ---------- DOCUMENTS / INVOICES ----------

print("=== DOCUMENTS (INVOICES) ===")

known_invoice_ids = [1910, 1914, 1925, 1928, 1935, 1939, 1943]

get_details_and_save(
    "documents",
    known_invoice_ids,
    "invoices.jsonl"
)

print("Extraction process completed.")
print("Check the generated JSONL files in:", OUTPUT_FOLDER)
