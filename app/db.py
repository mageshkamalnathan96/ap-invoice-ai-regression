"""SQLite storage and seed data for a fictional company, Maple Ridge Distribution Inc.

All vendors, purchase orders and invoices here are made up for demonstration.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager

from app import config

_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS vendors (
    vendor_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    currency TEXT NOT NULL,
    payment_terms_days INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS purchase_orders (
    po_number TEXT PRIMARY KEY,
    vendor_id TEXT NOT NULL REFERENCES vendors(vendor_id),
    lines TEXT NOT NULL            -- JSON: [{item_code, description, quantity, unit_price}]
);
CREATE TABLE IF NOT EXISTS goods_receipts (
    grn_number TEXT PRIMARY KEY,
    po_number TEXT NOT NULL REFERENCES purchase_orders(po_number),
    lines TEXT NOT NULL            -- JSON: [{item_code, quantity_received}]
);
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vendor_id TEXT NOT NULL,
    invoice_number TEXT NOT NULL,
    invoice_date TEXT NOT NULL,
    po_number TEXT,
    currency TEXT NOT NULL,
    lines TEXT NOT NULL,
    subtotal REAL NOT NULL,
    tax REAL NOT NULL,
    total REAL NOT NULL,
    status TEXT NOT NULL,
    approval_level TEXT,
    exceptions TEXT NOT NULL DEFAULT '[]',
    source TEXT NOT NULL DEFAULT 'api',
    extraction_engine TEXT,
    approved_by TEXT,
    hold_release_reason TEXT,
    payment_run_id INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS payment_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    invoice_count INTEGER NOT NULL,
    total_paid REAL NOT NULL
);
"""

VENDORS = [
    ("V1001", "Northern Steel Supply Inc.", "CAD", 30),
    ("V1002", "Lakeshore Office Products Ltd.", "CAD", 30),
    ("V1003", "Great Lakes IT Services Corp.", "CAD", 45),
    ("V1004", "Prairie Packaging Co.", "CAD", 30),
    ("V1005", "Atlantic Logistics Group", "CAD", 15),
]

PURCHASE_ORDERS = {
    "PO-50001": ("V1001", [
        ("STL-100", "Steel rods 10mm", 100, 12.50),
        ("STL-200", "Steel plates 4x8", 20, 85.00),
    ]),
    "PO-50002": ("V1002", [
        ("OFF-010", "Printer paper case", 50, 42.00),
        ("OFF-020", "Toner cartridge", 10, 129.99),
    ]),
    "PO-50003": ("V1003", [
        ("IT-500", "Business laptop", 20, 1450.00),
        ("IT-510", "Docking station", 20, 210.00),
    ]),
    "PO-50004": ("V1004", [
        ("PKG-001", "Corrugated boxes", 1000, 1.85),
        ("PKG-002", "Stretch wrap roll", 40, 24.50),
    ]),
    "PO-50005": ("V1005", [
        ("LOG-900", "Freight Toronto to Calgary", 12, 3250.00),
    ]),
    "PO-50006": ("V1003", [
        ("IT-600", "Rack server", 10, 9500.00),
    ]),
}

# Goods receipts. PO-50002 toner is a partial receipt (8 of 10) on purpose.
GOODS_RECEIPTS = {
    "GRN-70001": ("PO-50001", [("STL-100", 100), ("STL-200", 20)]),
    "GRN-70002": ("PO-50002", [("OFF-010", 50), ("OFF-020", 8)]),
    "GRN-70003": ("PO-50003", [("IT-500", 20), ("IT-510", 20)]),
    "GRN-70004": ("PO-50004", [("PKG-001", 1000), ("PKG-002", 40)]),
    "GRN-70005": ("PO-50005", [("LOG-900", 12)]),
    "GRN-70006": ("PO-50006", [("IT-600", 10)]),
}

# Paid invoice history, used as the baseline for amount anomaly detection.
HISTORY = {
    "V1001": [1650.00, 1820.00, 1745.00, 1900.00, 1580.00, 1710.00, 1800.00, 1690.00],
    "V1002": [2310.00, 2450.00, 2280.00, 2390.00, 2500.00, 2420.00],
}


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_conn():
    with _lock:
        conn = _connect()
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()


def init_db(reset: bool = False) -> None:
    with get_conn() as conn:
        if reset:
            for table in ("invoices", "payment_runs", "goods_receipts", "purchase_orders", "vendors"):
                conn.execute(f"DROP TABLE IF EXISTS {table}")
        conn.executescript(SCHEMA)
        if conn.execute("SELECT COUNT(*) FROM vendors").fetchone()[0]:
            return
        conn.executemany("INSERT INTO vendors VALUES (?, ?, ?, ?)", VENDORS)
        for po, (vendor, lines) in PURCHASE_ORDERS.items():
            conn.execute(
                "INSERT INTO purchase_orders VALUES (?, ?, ?)",
                (po, vendor, json.dumps([
                    {"item_code": c, "description": d, "quantity": q, "unit_price": p}
                    for c, d, q, p in lines
                ])),
            )
        for grn, (po, lines) in GOODS_RECEIPTS.items():
            conn.execute(
                "INSERT INTO goods_receipts VALUES (?, ?, ?)",
                (grn, po, json.dumps([{"item_code": c, "quantity_received": q} for c, q in lines])),
            )
        for vendor, totals in HISTORY.items():
            for i, total in enumerate(totals, start=1):
                subtotal = round(total / (1 + config.TAX_RATE), 2)
                conn.execute(
                    """INSERT INTO invoices (vendor_id, invoice_number, invoice_date, po_number, currency,
                       lines, subtotal, tax, total, status, approval_level, source)
                       VALUES (?, ?, ?, NULL, 'CAD', '[]', ?, ?, ?, 'PAID', 'AP_CLERK', 'history')""",
                    (vendor, f"HIST-{vendor}-{i:03d}", f"2026-0{(i % 4) + 5}-1{i % 9}",
                     subtotal, round(total - subtotal, 2), total),
                )


def row_to_invoice(row: sqlite3.Row) -> dict:
    data = dict(row)
    data["lines"] = json.loads(data["lines"])
    data["exceptions"] = json.loads(data["exceptions"])
    return data
