import pytest

from src.modules.patients.service import name_key, normalize_phone, phone_key


@pytest.mark.parametrize("raw", ["+91 98765 43210", "098765-43210", "(98765) 43210"])
def test_same_phone_written_differently_matches(raw):
    assert phone_key(normalize_phone(raw)) == "9876543210"


@pytest.mark.parametrize("raw", ["", "12345", "98765abc10", "1" * 16])
def test_bad_phone_is_rejected(raw):
    with pytest.raises(ValueError):
        normalize_phone(raw)


def test_name_ignores_case_spacing_and_punctuation():
    assert name_key("  R. KUMAR ") == name_key("r  kumar")


def test_name_keeps_combining_marks():
    # Hindi vowel signs are not "alphanumeric" but they distinguish names.
    assert name_key("मीना") != name_key("मोना")
