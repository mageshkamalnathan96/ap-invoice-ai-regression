"""Unit tests for AP business rules (no database, no HTTP)."""
from datetime import date, timedelta

import pytest

from app import rules

PO = {
    "po_number": "PO-1",
    "vendor_id": "V1",
    "lines": [{"item_code": "A", "quantity": 10, "unit_price": 100.0}],
}
GRN = [{"grn_number": "G-1", "lines": [{"item_code": "A", "quantity_received": 10}]}]


def inv(qty=10, price=100.0, vendor="V1", po="PO-1", item="A"):
    return {"vendor_id": vendor, "po_number": po,
            "lines": [{"item_code": item, "quantity": qty, "unit_price": price}]}


def codes(found):
    return [e["code"] for e in found]


class TestThreeWayMatch:
    def test_exact_match_has_no_exceptions(self):
        assert rules.three_way_match(inv(), PO, GRN, {}) == []

    @pytest.mark.parametrize("price", [98.0, 101.99, 102.0])
    def test_price_within_2_percent_tolerance_passes(self, price):
        assert rules.three_way_match(inv(price=price), PO, GRN, {}) == []

    @pytest.mark.parametrize("price", [102.01, 97.99, 150.0])
    def test_price_outside_tolerance_is_held(self, price):
        assert codes(rules.three_way_match(inv(price=price), PO, GRN, {})) == ["PRICE_VARIANCE"]

    def test_quantity_above_received_is_held(self):
        assert codes(rules.three_way_match(inv(qty=11), PO, GRN, {})) == ["QTY_EXCEEDS_RECEIPT"]

    def test_quantity_counts_earlier_invoices(self):
        # 6 already billed + 5 now = 11 > 10 received
        assert codes(rules.three_way_match(inv(qty=5), PO, GRN, {"A": 6})) == ["QTY_EXCEEDS_RECEIPT"]

    def test_item_not_on_po(self):
        assert codes(rules.three_way_match(inv(item="Z"), PO, GRN, {})) == ["ITEM_NOT_ON_PO"]

    def test_vendor_mismatch(self):
        assert "VENDOR_MISMATCH" in codes(rules.three_way_match(inv(vendor="V2"), PO, GRN, {}))

    def test_po_not_found(self):
        assert codes(rules.three_way_match(inv(), None, [], {})) == ["PO_NOT_FOUND"]

    def test_missing_po_number(self):
        assert codes(rules.three_way_match(inv(po=None), None, [], {})) == ["PO_MISSING"]


class TestDuplicates:
    @pytest.mark.parametrize("a,b", [("INV-000123", "INV123"), ("inv 123", "INV-0123"), ("123", "000123")])
    def test_invoice_number_normalisation(self, a, b):
        assert rules.normalize_invoice_number(a) == rules.normalize_invoice_number(b)

    def test_different_numbers_are_not_equal(self):
        assert rules.normalize_invoice_number("INV-123") != rules.normalize_invoice_number("INV-1230")

    def test_exact_duplicate_is_blocked(self):
        existing = [{"id": 1, "invoice_number": "INV-0042", "invoice_date": "2026-11-01", "total": 50.0}]
        new = {"invoice_number": "inv42", "invoice_date": date(2026, 11, 20), "total": 999.0}
        found = rules.check_duplicates(new, existing)
        assert codes(found) == ["DUPLICATE_INVOICE"]
        assert found[0]["severity"] == "BLOCK"

    def test_same_amount_within_7_days_is_possible_duplicate(self):
        existing = [{"id": 1, "invoice_number": "A-1", "invoice_date": "2026-11-01", "total": 500.0}]
        new = {"invoice_number": "A-2", "invoice_date": date(2026, 11, 7), "total": 500.0}
        assert codes(rules.check_duplicates(new, existing)) == ["POSSIBLE_DUPLICATE"]

    def test_same_amount_after_7_days_is_fine(self):
        existing = [{"id": 1, "invoice_number": "A-1", "invoice_date": "2026-11-01", "total": 500.0}]
        new = {"invoice_number": "A-2", "invoice_date": date(2026, 11, 9), "total": 500.0}
        assert rules.check_duplicates(new, existing) == []


class TestTotalsAndTax:
    LINES = [{"quantity": 2, "unit_price": 50.0}]  # subtotal 100, tax 13, total 113

    def test_calculate_totals(self):
        assert rules.calculate_totals(self.LINES) == (100.0, 13.0, 113.0)

    def test_matching_printed_totals_pass(self):
        assert rules.check_totals({"subtotal": 100.0, "tax": 13.0, "total": 113.0}, self.LINES) == []

    def test_wrong_tax_is_held(self):
        found = rules.check_totals({"subtotal": 100.0, "tax": 15.0, "total": 115.0}, self.LINES)
        assert codes(found) == ["TAX_MISMATCH", "TOTAL_MISMATCH"]

    def test_one_cent_rounding_is_tolerated(self):
        assert rules.check_totals({"tax": 13.01}, self.LINES) == []


class TestApprovalMatrix:
    @pytest.mark.parametrize("total,role", [
        (0.01, "AP_CLERK"), (5000.00, "AP_CLERK"), (5000.01, "AP_MANAGER"),
        (25000.00, "AP_MANAGER"), (25000.01, "FINANCE_DIRECTOR"),
        (100000.00, "FINANCE_DIRECTOR"), (100000.01, "CFO"),
    ])
    def test_boundaries(self, total, role):
        assert rules.approval_level(total) == role


class TestAnomalyAndDates:
    HISTORY = [1000.0, 1100.0, 950.0, 1050.0, 1000.0, 980.0]

    def test_normal_amount_not_flagged(self):
        assert rules.check_amount_anomaly(1150.0, self.HISTORY) == []

    def test_large_outlier_flagged(self):
        assert codes(rules.check_amount_anomaly(5000.0, self.HISTORY)) == ["AMOUNT_ANOMALY"]

    def test_not_enough_history_is_skipped(self):
        assert rules.check_amount_anomaly(99999.0, [100.0, 200.0]) == []

    def test_future_date(self):
        assert codes(rules.check_dates(date.today() + timedelta(days=1))) == ["FUTURE_DATED"]

    def test_stale_date(self):
        assert codes(rules.check_dates(date.today() - timedelta(days=400))) == ["STALE_INVOICE"]

    def test_today_is_fine(self):
        assert rules.check_dates(date.today()) == []
