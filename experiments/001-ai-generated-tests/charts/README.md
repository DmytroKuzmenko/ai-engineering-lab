# Reading and regenerating the figures

Run `./lab controls` for the hand-written demonstrations in `.lab/control-report/`. The four demonstration positions denote Mixed, Green, Broken and Legacy fixtures. The exported titles mark the synthetic origin. Only the Green fixture is eligible for the coverage and mutation panels.

[Preview the synthetic control heatmap](control-heatmap.svg). Rows A through D here identify fixtures in that order. The positions only exercise plotting and aggregation.

After collection and review, `./lab charts` generates the same six plots under `.lab/report/`. Each plot has an editable-text SVG and a 2420 × 1375 PNG. The report tables provide the underlying values. For a published study, keep the approved exports under a new revision directory here and link the corresponding snapshot.

| File stem | Reading the plot |
|---|---|
| detection | Fraction of twelve distinct faults detected per attempt, including failed attempts |
| reinforcement | Distinct reinforced faults and distinct reinforcing test cases per attempt |
| coverage | Line coverage against confirmed detection on eligible suites. The table also records branch coverage |
| mutation | Killed fraction against confirmed detection on eligible suites |
| heatmap | Number of suites detecting each fault over the attempted count in that arm |
| resources | Generation time, evaluation time and reported tokens with available-case counts |

An empty arm has no rate. Missing usage remains missing. Coincident points may overlap. Treat a sparse scatterplot as a list of observations. Table and chart denominators can differ because some measurements require passing reference tests.
