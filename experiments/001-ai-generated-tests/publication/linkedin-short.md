What if your AI-generated tests are protecting a bug?

Imagine a legacy .NET checkout. The offer says “10% off from €100.” The code applies it only above €100.

Suppose the assistant writes a test that expects the customer to pay €100 on a €100 basket. It passes. A developer fixes the comparison, the customer pays €90, and CI turns red.

That test can help document the old behavior. The risk comes when the team treats it as proof that the price is right.

I built a reproducible retail experiment to ask how the outcome changes when a model sees the implementation, the business rules or worked examples.

[Before posting, insert the reviewed number of affected suites, the attempted denominator and one limitation.]

When someone reviews a pricing test on your team, where do they look up the expected amount?

[Link to the published experiment revision]
