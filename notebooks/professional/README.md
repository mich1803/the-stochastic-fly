# Professional notebooks

Run in numerical order from the repository root or the notebook directory, using the environment and local data described in the [notebook guide](../README.md).

| Notebook | Reproduces |
| --- | --- |
| [05 · Graph construction and validation](05_graph_and_validation.ipynb) | Nested subgraphs, incoming-weight coverage, and sparse update validation. |
| [06 · Subgraph dynamics](06_subgraph_dynamics.ipynb) | Resting path asymmetry, paired weak-field response, covariance predictions, and a matched-strength control. |
| [07 · Full connectome](07_full_connectome.ipynb) | Exact cycle witness and a full-scale Monte Carlo experiment on the traced graph. |

The shared implementation lives in [`src/stochastic_fly`](../../src/stochastic_fly/). Each run exports tabular data in [`results/`](results/) and writes its figures to the [paper assets](../../site/assets/). The `06` and `07` curve tables contain one row per condition, independent chain and measurement time. The chain tables contain the resting observables, and the summary tables use the frame closest to two sweeps for the response comparison.
