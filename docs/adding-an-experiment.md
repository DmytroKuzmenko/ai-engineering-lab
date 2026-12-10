# Adding an experiment

1. Inspect the catalog and `experiments/` on the latest main branch. Reserve the next unused sequential three-digit ID. Check again before merging if another study is in progress. Never reuse an ID or renumber a published study.
2. Copy [the template](../templates/experiment/) into `experiments/NNN-descriptive-name/` and replace its placeholders. Keep the directory name stable for external links. Work in the existing Git repository.
3. Write a focused question, identify relevant sources and freeze the protocol. Define controls, independent units, measurement rules, missing-data handling and stop conditions before generation.
4. Choose the smallest suitable stack. Keep restore, build, test, analysis and publication assets in that directory. Pin versions and make the study runnable on its own. Create folders only when they have content. A shared framework needs demonstrated duplication across multiple studies.
5. Validate deterministic controls in isolated containers. Include a path-filtered workflow for that study. Keep credentials and paid services out of CI. Document platform assumptions, resource limits, one-time downloads and the offline command.
6. Record actual observations and failures. Publish reviewed, versioned snapshots only after checking privacy and attribution. Keep raw data private where appropriate and document any reproducibility limits.
7. Add a single catalog row with a relative link to the new README, scope, stack and evidence status. Check links from the rendered README. For LinkedIn, link directly to the study directory or an immutable commit. Leave earlier studies and snapshots untouched.
