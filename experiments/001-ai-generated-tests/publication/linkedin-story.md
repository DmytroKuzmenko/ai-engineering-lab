Imagine a team replacing a legacy .NET point-of-sale system.

Before moving checkout logic, they ask an AI assistant to capture the current behavior in tests. A customer buys three identical items for €10 in total. Each item can be returned separately.

The first refund is €3.33. The second is €3.33. The third is €3.33.

All the tests pass. The customer is still owed a cent.

In this hypothetical store, the rule is to round the cumulative refund and subtract what has already been paid. That puts the extra cent on the second return. A test written to preserve the old calculation could block exactly that change.

I'd want the migration team to capture what the system does today and ask the business which outcomes it wants to keep. Those questions can produce different tests for the same transaction.

I turned that distinction into a small, reproducible experiment using synthetic checkout and refund rules.

[Insert one reviewed observation with the full denominator and the relevant caveat.]

Which part of a legacy system would you want a domain expert to check before accepting generated tests?

[Link to the published study]
