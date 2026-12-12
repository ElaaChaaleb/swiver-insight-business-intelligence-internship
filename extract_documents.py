import os
import json
import time
from pathlib import Path

import requests
from dotenv import load_dotenv


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

ENV_FILE = BASE_DIR / ".env"

RAW_DIR = BASE_DIR / "data" / "raw"

RAW_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. LOAD .ENV
# ============================================================

print("=" * 70)
print("SWIVER DOCUMENT EXTRACTION")
print("=" * 70)

print(f"Project folder : {BASE_DIR}")
print(f".env location : {ENV_FILE}")

if not ENV_FILE.exists():
    raise FileNotFoundError(
        f"\nERROR: .env file not found:\n{ENV_FILE}\n"
        "\nCreate a .env file in the same folder as this script."
    )

load_dotenv(ENV_FILE, override=True)

TOKEN = os.getenv("SWIVER_TOKEN")

if not TOKEN:
    raise ValueError(
        "\nERROR: SWIVER_TOKEN is missing from .env.\n"
        "Your .env file must contain:\n"
        "SWIVER_TOKEN=YOUR_TOKEN"
    )

print("✓ API token loaded successfully")


# ============================================================
# 3. SWIVER API CONFIGURATION
# ============================================================

API_BASE_URL = "https://server.sandbox.swiver.io"

HEADERS = {
    "X-AUTH-TOKEN": TOKEN,
    "Accept": "application/json",
}


# ============================================================
# 4. EXTRACTION SETTINGS
# ============================================================

# ------------------------------------------------------------
# IMPORTANT:
#
# FIRST TEST:
# START_ID = 1945
# END_ID   = 1945
#
# After confirming it works, change these to a larger range.
# ------------------------------------------------------------

START_ID = 1945
END_ID = 1945


# Time between normal requests.
# Increase this if Swiver gives many 429 responses.
REQUEST_DELAY = 1.0


# Maximum number of retries after HTTP 429.
MAX_RETRIES = 6


# Maximum waiting time between retries.
MAX_WAIT = 120


# ============================================================
# 5. OUTPUT FILES
# ============================================================

IDS_FILE = RAW_DIR / "document_ids.txt"

RAW_FILE = RAW_DIR / "documents.ndjson"


# ============================================================
# 6. HTTP SESSION
# ============================================================

session = requests.Session()

session.headers.update(HEADERS)


# ============================================================
# 7. GET ONE DOCUMENT
# ============================================================

def get_document(document_id):

    url = (
        f"{API_BASE_URL}"
        f"/open_api/document/{document_id}"
    )

    for attempt in range(1, MAX_RETRIES + 1):

        try:

            response = session.get(
                url,
                timeout=30
            )

        except requests.RequestException as error:

            print(
                f"  Network error for ID {document_id}: "
                f"{error}"
            )

            wait = min(
                2 ** attempt,
                MAX_WAIT
            )

            print(
                f"  Waiting {wait}s before retry..."
            )

            time.sleep(wait)

            continue


        # ====================================================
        # SUCCESS
        # ====================================================

        if response.status_code == 200:

            try:

                data = response.json()

            except ValueError:

                print(
                    f"  ERROR: ID {document_id} "
                    f"returned non-JSON response."
                )

                return "error", None


            return "success", data


        # ====================================================
        # DOCUMENT NOT FOUND
        # ====================================================

        if response.status_code == 404:

            return "not_found", None


        # ====================================================
        # RATE LIMIT
        # ====================================================

        if response.status_code == 429:

            retry_after = response.headers.get(
                "Retry-After"
            )

            if retry_after:

                try:

                    wait = float(retry_after)

                except ValueError:

                    wait = min(
                        2 ** attempt,
                        MAX_WAIT
                    )

            else:

                wait = min(
                    2 ** attempt,
                    MAX_WAIT
                )


            print(
                f"  429 RATE LIMIT — "
                f"ID {document_id} — "
                f"waiting {wait:.1f}s "
                f"(attempt "
                f"{attempt}/{MAX_RETRIES})"
            )

            time.sleep(wait)

            continue


        # ====================================================
        # AUTHENTICATION ERROR
        # ====================================================

        if response.status_code in (401, 403):

            print()
            print("=" * 70)
            print("AUTHENTICATION ERROR")
            print("=" * 70)

            print(
                f"HTTP status: {response.status_code}"
            )

            print(
                "Swiver rejected the authentication."
            )

            print(
                "Check your SWIVER_TOKEN and API environment."
            )

            print()

            return "auth_error", None


        # ====================================================
        # OTHER HTTP ERROR
        # ====================================================

        print(
            f"  HTTP {response.status_code} "
            f"for ID {document_id}"
        )

        try:

            print(
                f"  Response: "
                f"{response.text[:300]}"
            )

        except Exception:

            pass

        return "error", None


    # ========================================================
    # MAX RETRIES REACHED
    # ========================================================

    return "rate_limited", None


# ============================================================
# 8. MAIN EXTRACTION
# ============================================================

def main():

    print()

    print(
        f"Base URL      : {API_BASE_URL}"
    )

    print(
        f"ID range      : {START_ID} → {END_ID}"
    )

    print(
        f"Request delay : {REQUEST_DELAY}s"
    )

    print(
        f"Raw directory : {RAW_DIR}"
    )

    print()

    print("-" * 70)


    # ========================================================
    # STATISTICS
    # ========================================================

    found = 0
    not_found = 0
    errors = 0
    rate_limited = 0


    # ========================================================
    # OPEN OUTPUT FILES
    # ========================================================

    with open(
        IDS_FILE,
        "w",
        encoding="utf-8"
    ) as ids_file, open(
        RAW_FILE,
        "w",
        encoding="utf-8"
    ) as raw_file:


        # ====================================================
        # LOOP THROUGH IDS
        # ====================================================

        for document_id in range(
            START_ID,
            END_ID + 1
        ):

            print(
                f"Checking document ID {document_id}..."
            )


            status, data = get_document(
                document_id
            )


            # =================================================
            # SUCCESS
            # =================================================

            if status == "success":

                found += 1


                # Get the actual ID returned by API.
                # If unavailable, use requested ID.
                if isinstance(data, dict):

                    real_id = data.get(
                        "id",
                        document_id
                    )

                else:

                    real_id = document_id


                print(
                    f"  ✓ FOUND — document ID = {real_id}"
                )


                # ---------------------------------------------
                # SAVE ID
                # ---------------------------------------------

                ids_file.write(
                    f"{real_id}\n"
                )

                ids_file.flush()


                # ---------------------------------------------
                # SAVE COMPLETE JSON RESPONSE
                # ONE DOCUMENT = ONE LINE
                # ---------------------------------------------

                raw_file.write(
                    json.dumps(
                        data,
                        ensure_ascii=False
                    )
                    + "\n"
                )

                raw_file.flush()


            # =================================================
            # NOT FOUND
            # =================================================

            elif status == "not_found":

                not_found += 1

                print(
                    f"  - ID {document_id}: 404 Not Found"
                )


            # =================================================
            # AUTH ERROR
            # =================================================

            elif status == "auth_error":

                errors += 1

                print()
                print(
                    "Extraction stopped because of "
                    "an authentication error."
                )

                break


            # =================================================
            # RATE LIMITED
            # =================================================

            elif status == "rate_limited":

                rate_limited += 1

                print(
                    f"  ! ID {document_id}: "
                    f"rate limit persisted after "
                    f"{MAX_RETRIES} retries"
                )


                # Wait before moving forward.
                print(
                    "  Waiting 30 seconds..."
                )

                time.sleep(30)


            # =================================================
            # OTHER ERROR
            # =================================================

            else:

                errors += 1

                print(
                    f"  ! ID {document_id}: "
                    f"unexpected error"
                )


            # =================================================
            # DELAY BETWEEN REQUESTS
            # =================================================

            time.sleep(
                REQUEST_DELAY
            )


    # ========================================================
    # FINAL SUMMARY
    # ========================================================

    print()

    print("=" * 70)
    print("EXTRACTION COMPLETE")
    print("=" * 70)

    print(
        f"Documents found       : {found}"
    )

    print(
        f"Documents not found   : {not_found}"
    )

    print(
        f"Other errors          : {errors}"
    )

    print(
        f"Persistent rate limits: {rate_limited}"
    )

    print()

    print(
        f"IDs file              : {IDS_FILE}"
    )

    print(
        f"Raw JSON file         : {RAW_FILE}"
    )

    print("=" * 70)


# ============================================================
# 9. RUN PROGRAM
# ============================================================

if __name__ == "__main__":
    main()