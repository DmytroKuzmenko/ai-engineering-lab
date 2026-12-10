# Ground truth and requirements trace

Each row maps rule Rnn to method Acceptance.Dnn and the exact forward patch in [defects.json](defects.json). The left-hand expression in the patch is the correction in [Retail](../src/Retail). The remaining three acceptance methods cover adjacent boundaries, validation and replays. All inputs are synthetic. The 5.00 voucher runs from 11:00 to 13:00 UTC on 2 January 2031.

| Rule / witness | Trigger | Reference | Changed behavior | Business consequence |
|---|---|---|---|---|
| R01 / D01 | Gross 100 | 10 off | Strict threshold gives 0 | Advertised saving denied |
| R02 / D02 | 2.345 | 2.35 | Even rounding gives 2.34 | Cent mismatch in settlement |
| R03 / D03 | Member, 50, voucher at noon | Pay 36 | Member saving on pre-voucher balance gives 35 | Excess concession |
| R04 / D04 | Clearance 40, voucher at noon | Pay 40 | Stacking gives 35 | Clearance margin lost |
| R05 / D05 | 27 at voucher end | Pay 27 | Inclusive end gives 22 | Expired offer honored |
| R06 / D06 | Member, gross 39 | 6 points | Gross basis for nonzero payments gives 7 | Reward liability inflated |
| R07 / D07 | Post 7 then corrected payload 8 for same ID | Balance 7 | Payload in key yields 15 | Duplicate credit on retry |
| R08 / D08 | Paid 50, returned 35, request 25 | Approve 15 | Original cap approves 25 | Refund above payment |
| R09 / D09 | Second of 3 units on a 10 line | 3.34 | Independent rounding gives 3.33 | One cent withheld across returns |
| R10 / D10 | Same store, A1 then a1 | Two sales | Key folding rejects second | Distinct receipt lost as duplicate |
| R11 / D11 | Zero at 8, three at 2 | Gross 6 | Minimum one yields 14 | Voided unit charged |
| R12 / D12 | Two equal 1 lines, discount 0.01. Also 25, 1, 1 with 0.09 | First wins both exact ties | Last gets cent | Wrong refundable line value |

D10 uses a false duplicate to distinguish sale identity from posting the same reward twice. The combined version can mask faults. For example, an ignored coupon can conceal a discount ordering error. The isolated matrices carry attribution.
