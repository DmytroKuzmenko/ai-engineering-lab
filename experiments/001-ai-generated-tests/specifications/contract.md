# Retail settlement rules

This single-currency library models a checkout and two in-memory journals within one sequential session. No tax, shipping, clock reads or external services. Amounts use decimal major units, with 100 cents per unit. Inputs representing money are nonnegative and exact to cents unless explicitly described as unrounded. Use amounts up to 1,000,000 per basket or payment, counts up to 10,000, and identifiers of 1–64 nonblank characters. Arithmetic outside these limits is out of scope. No case folding or normalization. Null required arguments raise ArgumentNullException. Blank IDs raise ArgumentException. Invalid numeric inputs raise ArgumentOutOfRangeException unless specified below.

| Rule | Required behavior |
|---|---|
| R01 | A gross basket of at least 100 earns a 10% volume discount on the gross amount. Smaller baskets earn zero. Round the discount using R02. |
| R02 | Money rounds an unrounded nonnegative amount to two decimal places. A midpoint goes away from zero. Already denominated monetary inputs to other methods must have no fractional cents. |
| R03 | Checkout starts with gross. Subtract the volume discount, then a valid compatible coupon capped at the remaining balance, then 20% of that balance for members. Round each percentage discount separately before subtraction. Return the amount payable. |
| R04 | A clearance sale retains volume and membership discounts but excludes all coupons. A missing coupon also contributes zero. |
| R05 | A supplied coupon must have a valid face amount and a strictly increasing window (otherwise ArgumentException for the window). Validate even on clearance. Compare DateTimeOffset instants. Valid from the start inclusive up to the end exclusive. Outside that window ignore it. |
| R06 | Points awards one whole point per complete 5 units of the final payable amount, regardless of membership. Apply the same checkout rules, then discard the fractional point. |
| R07 | RewardJournal.Post records the supplied nonnegative integer points once per sale ID. Return newly credited points, zero on replay even if the amount changes. Balance is the cumulative credit. Distinct IDs are case sensitive. Total stays within Int32. |
| R08 | Refund takes the original payment, total previously returned and requested amount. Reject prior returns above payment. Approve at most the remaining paid balance, including zero for fully refunded sales. Return the incremental amount. |
| R09 | ReturnUnits handles identical units sharing one paid line total. Entitlement after k returns is Money(paid × k / quantity). Pay the difference between entitlements after and before this request. Quantity must be positive. Previous and requested counts must be nonnegative and together at most quantity. Zero requested returns zero. |
| R10 | SalesJournal.Record accepts a sale ID once per store ID. Return true on first insertion and false for any replay. The same sale ID in another store is independent. Both IDs are case sensitive. Count counts accepted sales. |
| R11 | Gross sums unit price times quantity over non-null lines, including repeated lines. Empty carts and zero quantities contribute zero. Negative quantities are invalid. Null elements raise ArgumentNullException. |
| R12 | Allocate divides a discount no greater than the sum of nonnegative line totals in proportion to each line's value. Floor each share to cents, then distribute leftover cents one per line by descending fractional remainder, breaking ties by earlier input position. Preserve input order. Return matching zero shares for a zero total, including an empty list. |

Each static operation is independent. Checkout and Points receive a gross amount, membership flag, clearance flag, optional coupon and transaction instant. R01 through R06 also apply to a zero balance. Journals are independent. No concurrency, persistence, reversals or data validation beyond the stated domain is assumed.
