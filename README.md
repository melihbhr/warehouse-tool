# Warehouse Tool

A small Python program that simulates a warehouse process: weigh boxes, put them on a pallet, close the pallet and create its label.

**Weigh a box → check the weight → save it on the open pallet → close the pallet → create the label**

This is a learning project. It is not connected to a real scale, printer or ERP system.

## What version 1 does

- Calculates the net weight with the tare weight of each product
- Rejects wrong input, empty boxes and boxes above 50 kg, shows the reason and asks again
- Saves every box immediately in a SQLite database
- Allows different products on one pallet
- Gives every closed pallet a unique ID with date, shift and number, for example `2026-12-30-N-001`
- Continues an open pallet after a restart or a shift change

## How to run it

You only need Python 3.12. There is nothing else to install.

```
python main.py
```

The messages on the screen are in German, because the tool is meant for warehouse workers in Germany.

| Input | What happens |
|---|---|
| `12,48` | saves a box with this gross weight in kg |
| `produkt` | changes the product |
| `fertig` | closes the pallet and shows the label |
| `ende` | closes the program, an open pallet stays open |

## Example label

```
Palette: 2026-12-30-N-001
Anzahl Kartons: 2
Nettogewicht gesamt: 20,13 kg
Produkte:
  Schrauben: 1
  Rohr 20 mm: 1
```

## Files

| File | Purpose |
|---|---|
| `REQUIREMENTS.md` | what the system must do, each rule with its own ID |
| `main.py` | input and messages |
| `weights.py` | weight calculation and checks |
| `shifts.py` | shifts and pallet IDs |
| `database.py` | tables and all SQL |
| `labels.py` | label text |
| `test_*.py` | tests, each test name contains the requirement it checks |

## Tests

```
python -m unittest
```

## How it was made

1. **Requirements first.** I worked out the rules step by step with Claude (AI) and made the decisions, for example how shifts, open pallets and partial deliveries work.
2. **Code with Claude Code.** I gave small tasks, asked for a plan first and had it stop after each part.
3. **Review and testing.** Each part was checked before the commit. One example: all 42 tests passed, but the review showed that a pallet could be closed twice, which changed its ID. This became two new requirements (PAL-13 and PAL-14), new tests and a fix.

My first, smaller version, which I typed myself to learn the basics: [label-tool](https://github.com/melihbhr/label-tool)

## Not included yet

- Moving boxes between pallets (version 2)
- Packing lists, partial deliveries and shipping (version 3)
- A simulated scale: the weight is typed in for now
- Correcting a box that was saved with a wrong weight
