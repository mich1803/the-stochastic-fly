# Research notebooks

Each assignment combines study notes, a runnable setup, and exercises. Keep the assignment prompts when submitting your work so the code and written answers can be reviewed together.

| Notebook | Focus |
| --- | --- |
| [01 · From MaleCNS to detailed balance](assignments/01_from_malecns_to_detailed_balance.ipynb) | Build effective weights from contact counts and verify reversibility exactly on a small network. |
| [02 · Can spontaneous fluctuations predict a response?](assignments/02_fluctuations_and_step_response.ipynb) | Worked assignment comparing exact step responses with the equilibrium prediction from spontaneous covariance. |
| [03 · From exact dynamics to Monte Carlo](assignments/03_monte_carlo_response.ipynb) | Worked assignment with saved results. Check a single-site simulator and compare sampled response and covariance estimates with the exact finite-state reference. |
| [04 · How much precision can we buy with the same simulation budget?](assignments/04_precision_of_resting_estimates.ipynb) | Worked benchmark of independent starts, overlapping time windows, and conditional readout drift. |
| [05 · From a three-neuron circuit to a sparse connectome](assignments/05_graph_and_validation.ipynb) | Measure the incoming weight retained by each circuit and check sparse updates against a dense reference. |
| [06 · Irreversibility and response on nested circuits](assignments/06_subgraph_dynamics.ipynb) | Estimate path asymmetry and a readout-specific response gap with independent-chain intervals. |
| [07 · Irreversibility in the traced connectome](assignments/07_full_connectome.ipynb) | Prove nonreversibility with a two-cell cycle and measure time asymmetry over the full modeled CNS. |

The [professional notebooks](professional/) reproduce the graph audit, independent-chain estimates, and paper figures. Worked assignments 06 and 07 use the exported CSVs so that you can study the estimators without repeating the full simulations.

## Local setup

From the repository root, use one Python environment. If `.venv` already exists, start at the second command.

```powershell
uv venv .venv --python 3.11
uv pip install --python .venv/Scripts/python.exe -r notebooks/requirements.txt
```

Open the notebook in VS Code or another Jupyter-compatible editor and select `.venv/Scripts/python.exe` as the kernel. Place the following files from the [MaleCNS v1.0 release](https://male-cns.janelia.org/download/) in the repository's `data/` directory.

- `body-annotations-male-cns-v1.0-minconf-0.5.feather`
- `body-neurotransmitters-male-cns-v1.0.feather`
- `connectome-weights-male-cns-v1.0-minconf-0.5.feather`

The setup can also use the same files from a sibling `repo_malecns_legacy/data` directory. For another location, set `MALECNS_DATA_DIR` or change `DATA_DIR_OVERRIDE` in Notebook 01.
