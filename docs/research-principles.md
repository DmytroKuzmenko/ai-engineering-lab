# Research principles

**Start with a decision.** Describe the engineering choice, what evidence would change it, and what a null result would mean. Look up the closest comparable work. Distinguish replication, extension and conjecture.

**Separate the oracle from the implementation.** Write the rules and testable examples independently of the behavior under study. Keep evaluation inputs out of generation context. Check that known positives, negatives and failures take the intended paths.

**Freeze the comparison.** Specify the unit of analysis, interventions, order, exclusions, costs and denominators before collecting data. Preserve failures and label every control. Report the number of missing measurements and explain why they are missing.

**Preserve uncertainty.** Separate direct observations, human decisions and explanations. State plausible alternative causes. Never extrapolate beyond the task, model and sample studied. Record protocol amendments with their date, rationale and affected runs.

**Publish responsibly.** Use synthetic business data. Remove secrets, prompts containing private context and identifying environment details from exports. Keep a clear audit trail from a published number to its inputs and reviewed calculation.
