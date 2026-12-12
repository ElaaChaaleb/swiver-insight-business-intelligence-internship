"""
Builds the final, clean dataset for Power BI by combining:
  - customers.jsonl, products.jsonl, suppliers.jsonl  (from the API)
  - sales_2025.xlsx, sales_2026.xlsx                  (exported from Swiver UI)
  - purchases_2025.xlsx, purchases_2026.xlsx          (exported from Swiver UI)

RENAME your downloaded files to match the names above and put them
all in the SAME folder as this script before running it.

Output: customers.csv, products.csv, suppliers.csv,
        sales_invoices.csv, purchase_invoices.csv
"""

import json
import pandas as pd

# ---------- CUSTOMERS (from API) ----------
def build_customers():
    rows = []
    with open("customers.jsonl", encoding="utf-8") as f:
        for line in f:
            c = json.loads(line)
            rows.append({
                "customer_id": c.get("id"),
                "name": c.get("name"),
                "company_name": c.get("company_name"),
                "reference": c.get("reference"),
                "turnover": c.get("turnover"),
                "enabled": c.get("enabled"),
            })
    df = pd.DataFrame(rows)
    df.to_csv("customers.csv", index=False)
    print(f"customers.csv: {len(df)} rows")


# ---------- PRODUCTS (from API) ----------
def build_products():
    rows = []
    with open("products.jsonl", encoding="utf-8") as f:
        for line in f:
            p = json.loads(line)
            rows.append({
                "product_id": p.get("id"),
                "name": p.get("name"),
                "reference": p.get("reference"),
                "unit_price": p.get("unit_price"),
                "category": (p.get("category") or {}).get("label"),
                "brand": (p.get("brand") or {}).get("name"),
            })
    df = pd.DataFrame(rows)
    df.to_csv("products.csv", index=False)
    print(f"products.csv: {len(df)} rows")


# ---------- SUPPLIERS (from API) ----------
def build_suppliers():
    rows = []
    with open("suppliers.jsonl", encoding="utf-8") as f:
        for line in f:
            s = json.loads(line)
            rows.append({
                "supplier_id": s.get("id"),
                "name": s.get("name"),
                "company_name": s.get("company_name"),
                "reference": s.get("reference"),
            })
    df = pd.DataFrame(rows)
    df.to_csv("suppliers.csv", index=False)
    print(f"suppliers.csv: {len(df)} rows")


# ---------- SALES INVOICES (from Swiver UI export) ----------
def build_sales_invoices():
    df_2025 = pd.read_excel("sales_2025.xlsx")
    df_2026 = pd.read_excel("sales_2026.xlsx")
    df = pd.concat([df_2025, df_2026], ignore_index=True)

    # drop the "Total" summary row(s) and fully empty rows
    df = df[df["Facture"].notna()]
    df = df[df["Facture"] != "Total"]

    df = df.rename(columns={
        "Facture": "invoice_reference",
        "État": "state",
        "Code client": "customer_reference",
        "Raison sociale": "customer_name",
        "HT": "amount_ht",
        "Montant TVA": "vat_amount",
        "TTC": "total_amount",
        "Date d'échéance": "due_date",
    })

    df.to_csv("sales_invoices.csv", index=False)
    print(f"sales_invoices.csv: {len(df)} rows")


# ---------- PURCHASE INVOICES (from Swiver UI export) ----------
def build_purchase_invoices():
    df_2025 = pd.read_excel("purchases_2025.xlsx")
    df_2026 = pd.read_excel("purchases_2026.xlsx")
    df = pd.concat([df_2025, df_2026], ignore_index=True)

    df = df[df["Facture"].notna()]
    df = df[df["Facture"] != "Total"]

    df = df.rename(columns={
        "Facture": "invoice_reference",
        "État": "state",
        "Code client": "supplier_reference",
        "Raison sociale": "supplier_name",
        "HT": "amount_ht",
        "Montant TVA": "vat_amount",
        "TTC": "total_amount",
    })

    df.to_csv("purchase_invoices.csv", index=False)
    print(f"purchase_invoices.csv: {len(df)} rows")


# ---------- RUN EVERYTHING ----------
if __name__ == "__main__":
    build_customers()
    build_products()
    build_suppliers()
    build_sales_invoices()
    build_purchase_invoices()
    print("\nDONE. 5 clean CSV files ready to import into Power BI.")
