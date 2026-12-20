"""Load MaleCNS v1.0 and construct the signed, target-normalized graph."""

import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.ipc as ipc
from scipy import sparse


ANNOTATIONS = "body-annotations-male-cns-v1.0-minconf-0.5.feather"
TRANSMITTERS = "body-neurotransmitters-male-cns-v1.0.feather"
CONNECTIONS = "connectome-weights-male-cns-v1.0-minconf-0.5.feather"
SIGN_POLICY = {"acetylcholine": 1, "gaba": -1, "glutamate": -1, "histamine": -1}


def data_directory(root):
    candidates = (root / "data", root.parent / "repo_malecns_legacy" / "data")
    if os.environ.get("MALECNS_DATA_DIR"):
        candidates = (Path(os.environ["MALECNS_DATA_DIR"]).expanduser(),)
    for candidate in candidates:
        if all((candidate / filename).is_file()
               for filename in (ANNOTATIONS, TRANSMITTERS, CONNECTIONS)):
            return candidate
    raise FileNotFoundError("Set MALECNS_DATA_DIR to the three MaleCNS v1.0 Feather files.")


def locate(ids, values):
    index = np.searchsorted(ids, values)
    valid = (index < len(ids)) & (ids[np.minimum(index, len(ids) - 1)] == values)
    return index, valid


def build_coupling(data, ids, signs):
    """Keep traced endpoints, aggregate directed pairs and normalize input once."""
    pre_parts, post_parts, values = [], [], []
    with pa.memory_map(str(data / CONNECTIONS), "r") as source:
        reader = ipc.open_file(source)
        for batch_index in range(reader.num_record_batches):
            batch = reader.get_batch(batch_index)
            pre = batch.column("body_pre").to_numpy()
            post = batch.column("body_post").to_numpy()
            counts = batch.column("weight").to_numpy()
            pre_index, pre_valid = locate(ids, pre)
            post_index, post_valid = locate(ids, post)
            keep = pre_valid & post_valid & (pre != post) & (counts > 0)
            keep &= signs[np.minimum(pre_index, len(ids) - 1)] != 0
            pre_parts.append(pre_index[keep].astype(np.int32))
            post_parts.append(post_index[keep].astype(np.int32))
            values.append(counts[keep].astype(np.float32))

    pre = np.concatenate(pre_parts)
    post = np.concatenate(post_parts)
    counts = np.concatenate(values)
    del pre_parts, post_parts, values
    graph = sparse.coo_matrix((counts, (post, pre)), shape=(len(ids), len(ids))).tocsr()
    del pre, post, counts
    graph.sum_duplicates()
    # Counts are positive here. Compute Z before assigning signs by source column.
    full_strength = np.asarray(graph.sum(axis=1)).ravel()
    scale = np.divide(1, full_strength, out=np.zeros_like(full_strength), where=full_strength > 0)
    graph.data *= signs[graph.indices]
    graph = (sparse.diags(scale, format="csr") @ graph).tocsr()
    graph.sort_indices()
    return graph


def load_connectome(root):
    data = data_directory(root)
    annotations = pd.read_feather(data / ANNOTATIONS, columns=["bodyId", "status", "type"])
    cells = annotations.loc[annotations["status"].eq("Traced")].set_index("bodyId").sort_index()
    nt = pd.read_feather(data / TRANSMITTERS, columns=["body", "consensus_nt"]).set_index("body")
    signs = nt["consensus_nt"].map(SIGN_POLICY).reindex(cells.index).fillna(0).to_numpy(np.int8)
    signature = [
        (name, (data / name).stat().st_size, (data / name).stat().st_mtime_ns)
        for name in (ANNOTATIONS, TRANSMITTERS, CONNECTIONS)
    ]
    key = hashlib.sha256(repr((signature, SIGN_POLICY, "Traced-v1")).encode()).hexdigest()[:16]
    cache = root / ".cache" / f"malecns-{key}.npz"
    if cache.exists():
        return cells, sparse.load_npz(cache).tocsr()

    J = build_coupling(data, cells.index.to_numpy(), signs)
    cache.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=cache.parent, suffix=".npz", delete=False) as handle:
        pending = Path(handle.name)
    try:
        sparse.save_npz(pending, J, compressed=False)
        pending.replace(cache)
    finally:
        pending.unlink(missing_ok=True)
    return cells, J


def populations(cells):
    labels = cells["type"].to_numpy()
    groups = tuple(np.flatnonzero(labels == label) for label in ("LPLC2", "DNp01"))
    if any(len(group) == 0 for group in groups):
        raise ValueError("Both LPLC2 and DNp01 are required in the traced release.")
    return groups


def upstream_order(J, inputs, readouts):
    """Rank one-hop and two-hop suppliers of the two experimental populations."""
    magnitudes = abs(J)
    first = (
        np.asarray(magnitudes[inputs].mean(axis=0)).ravel()
        + np.asarray(magnitudes[readouts].mean(axis=0)).ravel()
    ) / 2
    relevance = first + magnitudes.T @ first
    anchors = np.union1d(inputs, readouts)
    # A stable sort breaks equal scores by body ID, the original cell ordering.
    ordered = np.argsort(-relevance, kind="stable")
    return np.concatenate([anchors, ordered[~np.isin(ordered, anchors)]])


def restrict(J, ordered, size, inputs, readouts):
    selected = np.sort(ordered[:size])
    return (
        J[selected][:, selected].tocsr(),
        np.searchsorted(selected, inputs),
        np.searchsorted(selected, readouts),
    )


def interpolate(J, alpha):
    """Return a CSC matrix with outgoing entries contiguous by source neuron."""
    if alpha == 1:
        return J.tocsc()
    result = ((1 + alpha) / 2 * J + (1 - alpha) / 2 * J.T).tocsc()
    result.eliminate_zeros()
    return result
