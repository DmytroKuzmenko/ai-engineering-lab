A legacy .NET service can have a passing test for exactly the wrong refund.

Consider a €50 payment with €35 already returned. The customer asks for another €25. The maximum refund is €15. A test that copies a cap based on the original payment can accept the full €25.

How often does a generated assertion catch that mistake? How often would the assertion block a correction?

I built a synthetic retail library with twelve business faults and one independently specified reference. The study compares four kinds of context.

- Implementation alone
- Implementation and written requirements
- Public signatures and requirements
- Implementation, requirements and worked examples

Each condition gets five fresh Claude Code sessions under the same prompt and feedback policy. Each generated xUnit suite runs against the reference, the combined implementation and each isolated fault, twice.

A change in pass/fail direction nominates a case for review. A reviewer checks the assertion and diagnostic against the business rule before giving credit. The primary score counts distinct faults per suite, so repeating the same assertion cannot inflate it.

[Insert reviewed per-arm detections out of twelve, reinforcing suites out of attempts, compilation failures and observed variation.]

I also measure line coverage and mutation score on the subset that passes the reference. That selection can exclude the very suites containing incorrect assertions.

[Insert the number of eligible suites and a descriptive comparison, or state that the subset is too small.]

Five runs per condition on one library make this a small engineering study. For a code review, I would ask the author to point from the expected refund amount back to an independent rule.

[Link to the published protocol, evidence and reproduction command]
