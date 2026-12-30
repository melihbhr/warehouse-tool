# Warehouse Tool: Requirements

A small simulation of a warehouse process: weigh boxes, put them on pallets, move them between pallets, check them against a packing list and ship them.

This is a learning project. It is not connected to a real scale, printer or ERP system.

## How to read this document

- Every requirement has a permanent ID. IDs are never reused or renumbered.
- **[N]** = necessity: without it, the result would be wrong.
- **[P]** = preference: helpful, but the system also works without it.

## Actors

- **Warehouse worker**: weighs boxes, closes pallets, moves boxes
- **Shipping clerk**: checks packing lists, approves partial deliveries, ships pallets
- **Scale** (external system, simulated): sends the gross weight

## Terms

| Term | German | Meaning |
|---|---|---|
| Gross weight | Brutto | box with content |
| Tare weight | Tara | empty box |
| Net weight | Netto | content only |
| Move | Umbuchung | a box goes from one pallet to another |
| Packing list | Packliste | what the customer ordered |
| Partial delivery | Teillieferung | an order is sent in several shipments |
| Delivery note | Lieferschein | document that goes with a shipment |

| Shift | German | Time |
|---|---|---|
| F | Frühschicht (early) | 06:00 to 14:00 |
| S | Spätschicht (late) | 14:00 to 22:00 |
| N | Nachtschicht (night) | 22:00 to 06:00 |

## BOX: Weighing boxes

- **BOX-01 [N]** The system shall calculate the net weight as gross weight minus tare weight.
- **BOX-02 [N]** The system shall accept weights written with a comma or a point.
- **BOX-03 [N]** The system shall reject a box if its net weight is zero or negative.
  - Reason: the box is empty or the weight is wrong.
- **BOX-04 [N]** The system shall reject the input if it is not a valid number.
- **BOX-05 [N]** After a rejection, the system shall show the reason and ask for the weight again.
- **BOX-06 [N]** The system shall save a valid box on the open pallet immediately, before the next weighing.
- **BOX-07 [N]** After saving a box, the system shall ask for the next weight.
- **BOX-08 [N]** The system shall give every box a unique ID that never changes.
- **BOX-09 [P]** After each box, the system shall show the number of boxes and the total weight on the current pallet.
- **BOX-10 [N]** The system shall record exactly one product for each box.
- **BOX-11 [N]** The system shall reject a box if its net weight is above 50 kg.
- **BOX-12 [N]** Every product shall have its own tare weight, and the system shall use it to calculate the net weight.

## PAL: Pallets and labels

- **PAL-01 [N]** When a pallet is closed, the system shall create a label with the pallet ID, number of boxes and total net weight.
- **PAL-02 [N]** The label shall list each product on the pallet with its number of boxes.
- **PAL-03 [N]** The system shall not close a pallet that has no boxes.
- **PAL-04 [N]** The system shall give a pallet its unique ID when it is closed. The ID consists of date, shift and number, for example `2026-12-27-F-001`.
- **PAL-05 [N]** The number shall start at 1 in each shift and continue after a program restart.
- **PAL-06 [P]** The system shall record which worker closed the pallet.
- **PAL-07 [N]** The system shall allow adding a box to a closed pallet until the pallet is shipped.
- **PAL-08 [N]** When a closed pallet changes, the system shall create a new label and mark the old one as invalid.
- **PAL-09 [N]** An open pallet shall stay open at the end of a shift, and the next shift can continue it.
- **PAL-10 [N]** For the night shift, the ID shall use the date on which the shift started.
- **PAL-11 [N]** The system shall not ship a pallet that is open or has no valid label.
- **PAL-12 [N]** The shift in the pallet ID shall depend on the time when the pallet is closed. The start time belongs to the new shift, for example 14:00 is S.
- **PAL-13 [N]** Only one pallet shall be open at a time.
- **PAL-14 [N]** A closed pallet shall not be closed again, and its ID shall never change.

## MOV: Moving boxes between pallets

- **MOV-01 [N]** The system shall allow moving a box from one pallet to another.
- **MOV-02 [N]** The system shall reject the move if one of the pallets is already shipped.
- **MOV-03 [N]** If a closed pallet is changed by a move, its label shall become invalid and a new label shall be created.
- **MOV-04 [N]** The system shall save every move with the box ID, both pallets and the time.
- **MOV-05 [N]** A move shall happen completely or not at all.
- **MOV-06 [N]** If a pallet becomes empty after a move, the system shall mark it as empty, make its label invalid and never reuse its ID.

## PCK: Packing list and shipping

- **PCK-01 [N]** The system shall compare the packing list with the boxes on all pallets of the shipment.
- **PCK-02 [N]** For each product, the system shall show how many boxes are missing or extra.
- **PCK-03 [N]** The system shall block the shipment if the packing list does not match.
- **PCK-04 [N]** If boxes are only missing, the shipping clerk can approve a partial delivery and shall enter a reason.
- **PCK-05 [N]** An order can have several shipments, and a shipment can have several pallets.
- **PCK-06 [N]** The label shall show the order ID and the shipment number.
- **PCK-07 [N]** The delivery note shall list what was sent before, what is in this shipment and what is still missing.
- **PCK-08 [N]** When everything is shipped, the order shall become completed and show all its shipments with date and products.

## DAT: Data

- **DAT-01 [N]** The system shall never delete boxes, pallets, labels or moves. It shall only change their status.
- **DAT-02 [N]** All data shall still be there after a restart.
- **DAT-03 [N]** Every record shall have a date and time.

## Versions

| Version | Requirements |
|---|---|
| 1 | BOX, PAL-01 to PAL-05, PAL-09, PAL-10, PAL-12 to PAL-14, DAT |
| 2 | MOV, PAL-07, PAL-08 |
| 3 | PCK, PAL-06, PAL-11 |

## Open questions

1. When is a pallet assigned to an order: when it is opened or when it is shipped? (PCK-06 depends on this.)
