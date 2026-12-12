"""AI quality gate: extraction accuracy on the labelled golden set must not drop below the threshold."""
import os

import pytest

from eval.evaluate_extraction import evaluate

MIN_OVERALL = float(os.getenv("EVAL_MIN_ACCURACY", "0.90"))
MIN_AMOUNTS = 0.98  # money fields matter most in AP, so they get a stricter bar


@pytest.fixture(scope="module")
def result():
    return evaluate()


@pytest.mark.eval
def test_overall_accuracy(result):
    assert result["overall_field_accuracy"] >= MIN_OVERALL


@pytest.mark.eval
@pytest.mark.parametrize("field", ["subtotal", "tax", "total", "lines"])
def test_money_fields_are_highly_accurate(result, field):
    assert result["per_field_accuracy"][field] >= MIN_AMOUNTS


@pytest.mark.eval
def test_every_layout_is_at_least_80_percent(result):
    for layout, acc in result["per_layout_accuracy"].items():
        assert acc >= 0.80, f"layout {layout} accuracy {acc:.0%}"
