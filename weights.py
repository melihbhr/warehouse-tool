"""Weight calculation and checks. All weights are whole grams."""

import re
from decimal import Decimal

MAX_NET_GRAMS = 50000

# Digits, then optionally a comma or point with 1 or 2 more digits.
WEIGHT_PATTERN = r"[0-9]+([.,][0-9]{1,2})?"


def parse_weight(text):
    """Turn a text in kg like "12,5" into grams. Return None if it is not valid."""
    text = text.strip()
    if not re.fullmatch(WEIGHT_PATTERN, text):
        return None
    kilograms = Decimal(text.replace(",", "."))
    return int(kilograms * 1000)


def calculate_net(gross, tare):
    """Return the weight of the content only."""
    return gross - tare


def check_net(net):
    """Return the reason for a rejection, or None if the net weight is fine."""
    if net <= 0:
        return "Nettogewicht ist null oder negativ. Karton leer oder Gewicht falsch."
    if net > MAX_NET_GRAMS:
        return "Nettogewicht ist über 50 kg."
    return None


def format_weight(grams):
    """Turn grams into a German text, for example 12500 into "12,50 kg"."""
    text = f"{grams / 1000:.2f}"
    return text.replace(".", ",") + " kg"
