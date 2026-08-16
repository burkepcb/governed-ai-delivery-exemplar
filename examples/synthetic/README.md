# Synthetic examples

Everything in this directory is fabricated for demonstration. Nothing here is
adapted from real people, students, employers, clients, or any other private
or proprietary source, whether identity-preserving or not.

`messy_input.csv` is the fixed input for [WO-001](../../work_orders/WO-001_SYNTHETIC_NORMALISATION.md).
It deliberately contains: inconsistent whitespace, case inconsistencies in a
field where normalisation is explicitly defined (email), one exact-duplicate
pair, one case/whitespace-equivalent duplicate pair, and two rows that fail
validation (a malformed email and a missing required field).
