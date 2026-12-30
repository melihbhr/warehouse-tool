"""Talks to the worker: asks for input and shows German messages."""

from datetime import datetime
from pathlib import Path

import database
from weights import calculate_net, check_net, format_weight, parse_weight

DATABASE_PATH = Path(__file__).parent / "warehouse.db"


def ask(question):
    """Ask the worker and return the answer in lower case without outer spaces."""
    return input(question).strip().lower()


def choose_product(db):
    """Show the products and return the chosen one, or None for "ende"."""
    products = database.get_products(db)
    print("\nProdukte:")
    for number, product in enumerate(products, start=1):
        print(f"  {number}: {product['name']} (Tara {format_weight(product['tare_g'])})")

    while True:
        answer = ask("Produktnummer (oder ende): ")
        if answer == "ende":
            return None
        for number, product in enumerate(products, start=1):
            if answer == str(number):
                print(f"Gewählt: {product['name']}")
                return product
        print(f"Ungültiges Produkt. Bitte eine Zahl von 1 bis {len(products)} eingeben.")


def show_pallet_totals(db, pallet_id):
    """Show the number of boxes and the total net weight of a pallet."""
    box_count, total_net = database.get_pallet_totals(db, pallet_id)
    print(f"Palette: Anzahl Kartons {box_count}, Netto gesamt {format_weight(total_net)}")


def show_open_pallet(db):
    """Tell the worker if there is an open pallet from before."""
    pallet = database.get_open_pallet(db)
    if pallet is not None:
        print("Offene Palette gefunden. Sie wird fortgesetzt.")
        show_pallet_totals(db, pallet["id"])


def weigh_box(db, product, answer):
    """Check the typed weight and save the box, or show why it is rejected."""
    gross = parse_weight(answer)
    if gross is None:
        print("Ungültige Eingabe. Bitte eine Zahl mit höchstens 2 Nachkommastellen"
              " eingeben, zum Beispiel 12,50.")
        return

    net = calculate_net(gross, product["tare_g"])
    reason = check_net(net)
    if reason is not None:
        print(f"Karton abgelehnt: {reason}")
        return

    now = datetime.now()
    pallet_id = database.open_pallet(db, now)
    box_id = database.save_box(db, pallet_id, product, gross, now)
    print(f"Karton {box_id} gespeichert: Netto {format_weight(net)}")
    show_pallet_totals(db, pallet_id)


def finish_pallet(db):
    """Close the open pallet and show its label, or warn if it is empty."""
    label = None
    pallet = database.get_open_pallet(db)
    if pallet is not None:
        label = database.close_pallet(db, pallet["id"], datetime.now())

    if label is None:
        print("Die Palette ist leer und kann nicht abgeschlossen werden.")
    else:
        print(f"\nPalette abgeschlossen. Etikett:\n{label}\n")


def work(db):
    """Ask for weights and commands until the worker types "ende"."""
    product = choose_product(db)
    while product is not None:
        answer = ask(f"{product['name']} - Brutto in kg (oder produkt, fertig, ende): ")
        if answer == "ende":
            return
        if answer == "produkt":
            product = choose_product(db)
        elif answer == "fertig":
            finish_pallet(db)
        else:
            weigh_box(db, product, answer)


def main(path):
    """Open the database, let the worker work and close the database again."""
    db = database.connect(path)
    database.create_tables(db)
    database.add_example_products(db, datetime.now())
    show_open_pallet(db)
    work(db)
    if database.get_open_pallet(db) is not None:
        print("Die offene Palette bleibt gespeichert.")
    print("Programm beendet.")
    db.close()


# Only runs with "python main.py", not when a test imports this file.
if __name__ == "__main__":
    main(DATABASE_PATH)
