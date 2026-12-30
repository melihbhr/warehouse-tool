"""Builds the text of a pallet label. No database, no screen output."""

from weights import format_weight


def build_label(code, box_count, total_net, product_counts):
    """Return the label text. product_counts is a list of (name, count) pairs."""
    lines = [
        f"Palette: {code}",
        f"Anzahl Kartons: {box_count}",
        f"Nettogewicht gesamt: {format_weight(total_net)}",
        "Produkte:",
    ]
    for name, count in product_counts:
        lines.append(f"  {name}: {count}")
    return "\n".join(lines)
