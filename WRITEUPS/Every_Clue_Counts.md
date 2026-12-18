# Shaastra CTF Writeup — Every Clue Counts

> **Event:** Shaastra CTF Prelims Round 2  
> **Date solved:** 18 December 2026  
> **Challenge:** osint / Every Clue Counts (199 pts)  
> **Flag:** `Shaastra{900_NICOLLET_MALL}`

## Challenge description (as given)

> During a routine background verification, an investigator recovered a partial transcription of a retail receipt from a suspect's cloud backup. The store name, logo, address, barcode, date and payment details are all missing — only the transaction footer and item list survived.
>
> The suspect claims they were out of the country on the day of purchase, and that they went to "some mall".
>
> Receipt fragment:
>
> ```text
> Expect More. Pay Less
> Rec#: 0-1375-0044-9281
> Items: Winter Gloves, Lip Balm, Deep Moisturizer
> ```
>
> Using only what's on the receipt, find exactly where this transaction took place.
>
> Flag format: `Shaastra{NAME_OF_THE_MALL}` — official name of the mall, uppercase, spaces as underscores, no locality name (e.g. `Shaastra{PHOENIX_MARKETCITY}`).

## Step 1 — Identify the retailer from the slogan

"Expect More. Pay Less." is **Target**'s slogan (in use since 1994). So this
is a Target receipt footer, and the `REC#` is Target's receipt/record number.

## Step 2 — Decode the REC#

Target REC#s are hyphenated groups (type–store–register–transaction in the
commonly cited decoding, e.g. employee guides: "Second group of digits is
store #, third group is register #, last group is trans #"):

```text
0 - 1375 - 0044 - 9281
│     │       │       └─ transaction number
│     │       └─ register number
│     └─ store number = 1375
└─ receipt type
```

So the purchase was made at **Target store #1375**.

## Step 3 — Look up store #1375

```text
Target T-1375 "Mpls Nicollet Mall"
900 Nicollet Mall
Minneapolis, MN 55403-2530
(612) 338-0085
```

(target.com/sl/mpls-nicollet-mall/1375 — the store number is the trailing
number in the store-page URL.)

The store sits in the **900 Nicollet Mall** building/complex on Nicollet Mall
in downtown Minneapolis — listed in mall/centre directories under the name
**"900 Nicollet Mall"**.

## Step 4 — Format the flag

Official mall name, uppercase, spaces as underscores, no locality (city)
name:

```text
900 Nicollet Mall  →  900_NICOLLET_MALL
Shaastra{900_NICOLLET_MALL}
```

Submitted on the platform: `Flag successfully submitted!` — completing the
team's 16/16.

## Dead ends

- `Shaastra{NICOLLET_MALL}` (and `...{MPLS_NICOLLET_MALL}`,
  `...{MINNEAPOLIS_NICOLLET_MALL}`, `...{NICOLLET}`): all rejected. The
  expected string is the centre's full listed name including the house
  number, `900_NICOLLET_MALL` — a reminder to copy the directory/official
  name verbatim instead of trimming it.
- Reading the REC# with the longer employee format
  (type–datecode–store–register–transaction–checkdigit) points at store
  #0044 (Oklahoma City South, a standalone store, not a mall) — inconsistent
  with the "some mall" story and with the valid-looking groups here
  (register `0044`, transaction `9281`).
- The item list (winter gloves, lip balm, moisturizer) is consistent flavour
  for a cold-climate Minneapolis purchase; the location is fully determined
  by the slogan + REC# store group.

## Flag

```text
Shaastra{900_NICOLLET_MALL}
```
