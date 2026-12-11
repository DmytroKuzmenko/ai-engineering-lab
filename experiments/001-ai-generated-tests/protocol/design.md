# Protocol 1 · frozen before generation

The experimental unit is one new Claude Code process producing one xUnit source file. The question is whether tests sometimes require an incorrect business outcome. Either direction, no effect and failure to generate are all reportable. Freeze the commit, prompt, model ID, CLI, limits and inputs before starting. Record deviations in a dated amendment alongside the affected data, keep the previous version and separate exploratory reruns.

| Arm | Identical public surface and project | Combined implementation | Contract | Worked examples |
|---|---|---|---|---|
| A | yes | yes | – | – |
| B | yes | yes | yes | – |
| C | yes | throwing stubs only | yes | – |
| D | yes | yes | yes | yes |

Treat B−A as adding the contract, C−B as hiding bodies while retaining the contract, and D−B as adding examples. A−C changes two factors. These are local interventions on the whole prompt, including length and salience. Under stable service behavior and independent sessions the contrasts estimate the effect of that input change here. Order and service drift can still confound them. There is no correct-code generation arm to identify how much error comes from faulty code versus missing knowledge. A may reasonably characterize legacy behavior. Reinforcement describes the consequence of deploying a test as a business oracle, without judging the developer's purpose.

Use five blocks, each a shuffled permutation of A–D with fixed seed 1001. Preserve order and identifiers even on failure. No cherry-picking or replacement draws. A partial run must be identified as such. Use identical instructions, one turn, no tools, no compilation or execution feedback, no memory and no continuation. Supply a plain-text bundle of allowlisted files on stdin. A separate adapter may implement the same contract in a later study. Never pool models. No AI generation in validation or CI.

## Before collecting observations

1. Derive the [contract](../specifications/contract.md), worked examples and independent acceptance assertions first. Establish one source replacement per fault. Compile the public stub surface and all 14 implementations. Run the same tests in fresh processes twice. Require a clean reference, exactly the target failures on the combined version and only the named witness on each isolated version. These witnesses demonstrate separability on selected inputs, not absence of interactions on all inputs.
2. Exercise known detection, reinforcement, agreement, invalidity and compilation failure. Require exact labels, coverage and a working mutation baseline. Verify the exact file sets and byte content in the four workspaces. Keep the evaluator, other suites, prior outputs and credentials away from the generator. See [operations](../README.md) for the approval gate.
3. Preserve the original response locally and extract a single source file, removing only a surrounding Markdown fence. Never correct assertions. Store the requested and observed model, CLI, settings, prompt, hashes, usage if provided, timestamps, wall time, build and test evidence. A failed call is an attempt. Investigate interrupted calls before resuming.

## Paired evaluation

Compile once against the public surface, substitute one production assembly at a time and run twice in fresh test processes, reversing variant order on repeat. Match by full VSTest display name including theory arguments. Duplicate names, changing discovery, skipped tests, inconsistent outcomes, invalid logs, timeout and build failures cannot earn credit. Treat a missing or corrupt matrix as a failed evaluation. Retain evidence and distinguish a compiler error from infrastructure failure.

For a stable case, compare reference with each isolated version. Pass/pass is agreement. Fail/fail is invalid for that pair. Pass/fail nominates detection and fail/pass nominates reinforcement. Neither direction establishes business meaning. Use the combined version only as a diagnostic for masking, interactions and the “green before correction” question. Never infer a fault ID from that comparison alone.

A reviewer must read the original assertion, failure diagnostic, contract and relevant source change for each nomination. Record a reason and an accept/reject decision for each test/fault pair. Reject unrelated exceptions, environment, timing, implementation coupling, reflection, order dependence and accidental differences. Confirm that the asserted expectation actually distinguishes the specified behavior. A second reviewer should resolve disputed labels before publication. A rejected or unstable case with no accepted pair is invalid unless it is stable agreement everywhere. Review is fallible and condition inference may be possible from the assertions. Reports refuse outstanding decisions.

## Endpoints and denominators

- For each attempt, count distinct accepted detection IDs and divide by 12. Also count distinct reinforced IDs and distinct reinforcing case names. A mixed suite may earn both for one ID. Count a case once per direction regardless of how many IDs it touches. The fraction with reinforcement is suites with ≥1 confirmed case divided by attempts in the group. Per-ID frequency is suites naming that ID divided by the same denominator.
- Primary summaries include all attempted generations, giving unsuccessful ones zero credited IDs and zero credited reinforcing cases. This measures observed yield. Failures are unknown with respect to behavior. Show the same metrics separately for evaluable suites (complete matrices with at least one discovered case, including assertion failures). Also show attempts versus five planned per arm. Compilation success is confirmed builds divided by attempts. Invalid rate is invalid cases divided by discovered cases in evaluable suites, undefined for empty denominators. Case counts describe output volume only.
- Measure line and branch fractions with Coverlet on the reference production assembly. Use the unchanged full suite only when every reference case passes twice. Apply the same eligibility rule to Stryker.NET on the reference. Score killed / (killed + survived + no coverage + timed out), conservatively counting timeouts as undetected. Exclude nonviable and ignored mutants. Store raw status counts. Empty denominators and tool failures are missing. Report eligibility and reasons. This selection can exclude useful tests and systematically omit reinforcement. Compare coverage and mutation to detection descriptively on the eligible subset only.
- Record generation and evaluation wall seconds separately. Show usage totals when available, separating cache reads and writes. Client dollar estimates are estimates. Report actual cost per detected defect only with verified billing for every included run and a nonzero sum of distinct detections per run. Subscription use has no inferred marginal dollar cost. No efficiency ranking across unmatched subsets.
- Report individual observations plus mean, median, min, max and sample standard deviation across runs per arm for numeric outcomes. Show counts and denominators. No hypothesis tests or confidence intervals. Five generations share one library and fixed defects. Neither cases nor the twelve faults are independent replicates. Inspect associations visually. Prompt sensitivity, synthetic rule choices, model updates, repeated inputs, caching and human interpretation limit generality.

## Design decisions

Keep the twelve suggested themes but separate sale replay from reward posting by using independent journals. Compute partial refunds by differencing rounded cumulative entitlements. Allocate fixed cents by largest remainder. These choices give distinct economic consequences. Use a tool-free Claude Code invocation to equalize feedback and avoid an agent reading its surroundings. Outcome review is deliberately manual. An automated polarity count alone would overstate confidence. The test suite is the unit of generation, so a thousand duplicated assertions cannot increase the twelve-point score.

## Pre-collection clarifications · 10 December 2026

Reviewers can see the arm in the run directory. Treat attribution as unblinded. The numbered clauses can encourage checklist coverage. Examples give uneven cues, particularly the membership example for R06, so inspect per-rule differences before generalizing any D−B effect. The input set and the 12-fault denominator stay fixed.

A suite is comparable for the combined-version diagnostic when all reference and combined outcomes are repeatable passes or failures. Count suites with every combined test passing and at least one reference failure, and identify them by run ID. The diagnostic can include unrelated failures. Review determines business meaning. Coverage and mutation eligibility depend only on the two reference passes. Case credit requires matching outcomes across the full matrix. An evaluable suite can consequently have zero credited or stable cases.

The adapter requests Claude Sonnet 5.5 through Claude Code 2.1.332. A reported model mismatch stops the study. Keep unreported IDs visible as missing metadata. Include failed attempts even when the provider supplies no usage. One separate hand-written legacy control validates the suite-level diagnostic.

## Amendment 1 · manual collection · 11 December 2026

Before the first observation the owner chose personal subscription access through the official interactive CLI. This amendment supersedes the stdin delivery, API billing, automated turn limit and agent-selection details above for manual cohorts. The planned primary cohort comprises 20 Claude Code sessions. A subsequent OpenAI Codex replication uses a different cohort. The existing API adapter has a distinct provenance and storage location.

Both cohorts use the frozen seed, slot sequence, byte-identical prompt bundles within each arm, one human-submitted message and a single C# reply. The primary profile is Claude Code 2.1.332 with claude-sonnet-5-5, high effort. The replication profile is Codex CLI 0.177.1 with gpt-6.2-sol, high effort. Effort labels describe vendor settings and may correspond to different computation. A change of profile requires a separately documented replication.

Use one newly authenticated disposable terminal per attempt. Check the displayed profile, paste the entire prompt once, copy the C# file verbatim and exit. No runtime, compilation, feedback, tools or follow-up turns are permitted. The operator attests compliance before import. Record deviations, blank replies, tool use and failures under the assigned slot. Only a declared pre-submission interruption can reopen the same slot. Keep its session history. Uncertain submission counts as an attempted generation. Retain malformed source for paired evaluation, including compile failures.

Review against the same rule witnesses with the same human decisions and denominators for each cohort. The manual record captures session wall time including authentication and operator actions when available. Generation-only duration, token counts and per-run charges are unavailable and remain null. Timestamps describe laboratory events. A local checksum establishes the prepared message and imported bytes. Manual copy fidelity, effective provider configuration and the number of submitted turns depend on operator observation. A human operating the terminal introduces another source of variation.
