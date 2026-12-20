<p align="center">
  <a href="https://mich1803.github.io/the-stochastic-fly/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/masthead-dark.svg">
      <img src="site/assets/mosca_halftone_panoramica.svg" alt="A fruit fly between two flight trails" width="640">
    </picture>
  </a>
</p>

<h1 align="center">The Stochastic Fly</h1>
<p align="center"><em>From Detailed Balance to Irreversible Dynamics</em></p>
<p align="center">
  <a href="https://mich1803.github.io/the-stochastic-fly/"><strong>Read the paper</strong></a>
  ·
  <a href="./notebooks/">Open the research notebooks</a>
</p>

The Stochastic Fly studies a stochastic binary neural network whose couplings are derived from the MaleCNS fruit fly connectome. A symmetric network provides a reversible Gibbs reference. A two-neuron cycle proves that restoring the directed couplings breaks detailed balance in the model of all 165,122 traced cells. Exact enumeration resolves a small response gap in a three-cell circuit. In larger simulations, the estimated response gap at the DNp01 readout remains uncertain.

Michele Magrini · Mathematical Models for Neural Networks · Sapienza University of Rome

## Research notebooks

| Notebook | Exercise |
| --- | --- |
| [01–04 · Exact dynamics and Monte Carlo](notebooks/README.md) | Build the three-cell circuit, solve its stationary dynamics and compare sampled response estimators with the exact result. |
| [05 · Anatomical coverage](notebooks/assignments/05_graph_and_validation.ipynb) | Expand nested circuits and validate the sparse simulator. |
| [06 · Subgraph dynamics](notebooks/assignments/06_subgraph_dynamics.ipynb) | Measure time asymmetry and estimate the response gap on circuits up to 8,192 neurons. |
| [07 · Full connectome](notebooks/assignments/07_full_connectome.ipynb) | Derive the exact cycle witness and estimate time asymmetry across 165,122 traced neurons. |

The [professional notebooks](notebooks/professional/) reproduce the graph audit, independent-chain estimates, and figures. The [notebook guide](notebooks/README.md) lists dependencies, input data, and the worked assignments.

## Local preview

From the repository root, serve the paper with Python and open the [local preview](http://127.0.0.1:8765/).

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory site
```

The site is plain HTML, CSS and JavaScript. The Pages workflow publishes [`site/`](site/) on updates to `main`.

## Data and figures

- The [MaleCNS v1.0 release](https://male-cns.janelia.org/download/) provides contact counts, annotations, transmitter predictions, and skeletons. See [Berg et al. (2026)](https://doi.org/10.1016/j.cell.2026.08.015) for the acquisition and reconstruction methods.
- Figure 3 uses MaleCNS skeletons and cell positions to illustrate the LPLC2 and DNp01 populations. [`scripts/render_anatomy.py`](scripts/render_anatomy.py) regenerates it from the morphology exports using NumPy and Matplotlib. Pass the folder containing `anatomy.json` and `full-cns.json` as its positional argument.
- Figure 1 is an illustrative micrograph. Figure 2 shows the public Stonkfly and Doomfly interfaces. The composite images were supplied with the draft. Original image credits and reuse terms remain to be verified.
