# Reproducibility

Use the commit referenced by the publication. Open the experiment directory and follow its README without running another study. Record the revision, platform, dependency lock files and image digests. Document network use during dependency acquisition separately from offline validation.

Three operations answer different questions.

1. **Validate the harness.** Run deterministic controls without an AI account. Inspect the expected and observed classifications and any tool failures.
2. **Replay analysis.** Use an immutable, reviewed snapshot. Regenerate tables and charts into a fresh ignored directory. Compare measurements and denominators. File timestamps and renderer metadata may differ.
3. **Replicate generation.** Obtain separate approval and budget first. Preserve inputs, prompts, hashes, model and configuration. A rerun can yield different tests even with identical settings. Treat it as a new sample.

Keep installed dependencies, raw responses and temporary reports under the study's ignored `.lab/` directory. Only export reviewed files. A published snapshot is append-only. If an analysis changes, add a dated revision linking to the original and explaining the difference. Keep a direct link to the original Git commit in the publication.
