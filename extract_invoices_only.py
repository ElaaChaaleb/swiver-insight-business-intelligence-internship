"""
Fetches ONLY the 7 known invoices - kept separate from the customers/
products/suppliers script so it doesn't inherit their request count
and trip the server's rate limiting.

Run this on its own, ideally a minute or two after your last script run
(gives the server time to "forget" the earlier requests).
"""

import requests
import json
import time

TOKEN = "SW-55JcPQemzUGkuDDfqikL"
HEADERS = {
    "X-AUTH-TOKEN": TOKEN,
    "User-Agent": "PostmanRuntime/7.36.0",
    "Accept": "application/json",
    "Connection": "close",
}
BASE_URL = "https://sandbox-server.swiver.io/open_api/documents"

invoice_ids = [1910, 1914, 1925, 1928, 1935, 1939, 1943]

results = []

for doc_id in invoice_ids:
    url = f"{BASE_URL}/{doc_id}"
    response = None

    for attempt in range(5):
        try:
            response = requests.get(url, headers=HEADERS, timeout=15)
            if response.status_code == 200:
                break
            if "No route found" in response.text:
                wait = 10 * (attempt + 1)  # 10s, 20s, 30s, 40s, 50s
                print(f"  Blocked on id={doc_id}, waiting {wait}s before retry {attempt + 1}/5...")
                time.sleep(wait)
                continue
            break  # some other status (e.g. real 404) - no point retrying
        except requests.exceptions.ConnectionError:
            print(f"  Connection error on id={doc_id}, waiting 10s...")
            time.sleep(10)

    if response is not None and response.status_code == 200:
        results.append(response.json())
        print(f"OK id={doc_id}  reference={response.json().get('reference')}")
    else:
        status = response.status_code if response is not None else "no response"
        print(f"FAILED id={doc_id}: {status}")

    time.sleep(4)  # long, deliberate pause between each invoice

with open("invoices.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print(f"\nDONE. Saved {len(results)} out of {len(invoice_ids)} invoices to invoices.json")
