"""Export independent-chain estimates and plot Student t intervals."""

import numpy as np
import pandas as pd
from scipy.stats import t


COLORS = {"symmetric": "#62dced", "anatomical": "#ffb454", "matched": "#c5a5ff",
          "half": "#96b9e8"}
BACKGROUND = "#090e14"


def condition_tables(result, name, size, alpha, gain, input_size):
    rows = len(result["entropy"])
    time = result["time"]
    response = result["response"].ravel()
    predictor = result["predictor"].ravel()
    curves = pd.DataFrame({
        "condition": name,
        "neurons": size,
        "chain": np.repeat(np.arange(rows), len(time)),
        "time": np.tile(time, rows),
        "response": response,
        "predictor": predictor,
        "gap": response - predictor,
    })
    chains = pd.DataFrame({
        "condition": name,
        "neurons": size,
        "chain": np.arange(rows),
        "alpha": alpha,
        "gain": gain,
        "entropy": result["entropy"],
        "input_first": result["rest_first"][:, 0] / input_size,
        "input_last": result["rest_last"][:, 0] / input_size,
        "readout_first": result["rest_first"][:, 1],
        "readout_last": result["rest_last"][:, 1],
    })
    return curves, chains


def interval(values, axis=0):
    values = np.asarray(values)
    count = values.shape[axis]
    center = values.mean(axis=axis)
    half = t.ppf(.975, count - 1) * values.std(axis=axis, ddof=1) / np.sqrt(count)
    return center, half


def summarize(curves, chains, target_time=2):
    rows = []
    for (size, name), group in chains.groupby(["neurons", "condition"], sort=False):
        run = curves.loc[curves["neurons"].eq(size) & curves["condition"].eq(name)]
        lag = min(run["time"].unique(), key=lambda value: abs(value - target_time))
        lag_rows = run.loc[run["time"].eq(lag)].set_index("chain").reindex(group["chain"])
        row = {"neurons": size, "condition": name, "alpha": group.alpha.iloc[0],
               "gain": group.gain.iloc[0], "lag": lag}
        for column in ("entropy", "response", "predictor", "gap", "input_drift", "readout_drift"):
            if column == "input_drift":
                values = group["input_last"] - group["input_first"]
            elif column == "readout_drift":
                values = group["readout_last"] - group["readout_first"]
            elif column == "entropy":
                values = group["entropy"]
            else:
                values = lag_rows[column]
            row[column], row[column + "_half95"] = interval(values)
        rows.append(row)
    return pd.DataFrame(rows)
