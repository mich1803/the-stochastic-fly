"""Random sequential heat-bath dynamics with sparse field updates."""

from concurrent.futures import ThreadPoolExecutor

from numba import njit
import numpy as np


@njit(cache=True, nogil=True, inline="always")
def update_site(sigma, recurrent, pointers, targets, weights, site, uniform, beta, gain, bias):
    log_odds = beta * (gain * recurrent[site] + bias)
    if log_odds >= 0:
        probability = 1 / (1 + np.exp(-log_odds))
    else:
        odds = np.exp(log_odds)
        probability = odds / (1 + odds)
    change = int(uniform < probability) - sigma[site]
    if change != 0:
        sigma[site] += change
        # Changing a source modifies only the target fields in this CSC column.
        for edge in range(pointers[site], pointers[site + 1]):
            recurrent[targets[edge]] += change * weights[edge]
    return change * log_odds


@njit(cache=True, nogil=True)
def replay(sigma, recurrent, pointers, targets, weights, sites, uniforms, beta, gain, bias):
    """Expose the complete small trajectory for pathwise tests."""
    history = np.empty((len(sites) + 1, len(sigma)), dtype=np.int8)
    history[0] = sigma
    for t in range(len(sites)):
        update_site(sigma, recurrent, pointers, targets, weights,
                    sites[t], uniforms[t], beta, gain, bias)
        history[t + 1] = sigma
    return history, recurrent


@njit(cache=True, nogil=True)
def resting_chain(sigma, recurrent, pointers, targets, weights, inputs, readouts,
                  beta, gain, bias, burn, block_steps, n_blocks, stride, n_starts, seed):
    np.random.seed(seed)
    size = len(sigma)
    starts = np.empty((n_starts, size), dtype=np.int8)
    fields = np.empty((n_starts, size), dtype=np.float64)
    observations = np.empty((n_blocks + 1, 2), dtype=np.float64)
    entropy = np.zeros(n_blocks)

    for _ in range(burn):
        update_site(sigma, recurrent, pointers, targets, weights,
                    np.random.randint(size), np.random.random(), beta, gain, bias)

    for block in range(n_blocks + 1):
        observations[block, 0] = sigma[inputs].sum()
        observations[block, 1] = sigma[readouts].mean()
        if block == n_blocks:
            break
        if block % stride == 0 and block // stride < n_starts:
            starts[block // stride] = sigma
            fields[block // stride] = recurrent
        # The single-flip log forward/backward probability ratio is beta*phi*delta.
        for _ in range(block_steps):
            entropy[block] += update_site(
                sigma, recurrent, pointers, targets, weights,
                np.random.randint(size), np.random.random(), beta, gain, bias,
            )
    return observations, entropy, starts, fields


@njit(cache=True, nogil=True)
def paired_response(starts, fields, pointers, targets, weights, input_mask,
                    readouts, beta, gain, bias, epsilon, block_steps, blocks, seed):
    np.random.seed(seed)
    size = starts.shape[1]
    mean = np.zeros(blocks + 1)
    for trial in range(len(starts)):
        plus, minus = starts[trial].copy(), starts[trial].copy()
        field_plus, field_minus = fields[trial].copy(), fields[trial].copy()
        for block in range(1, blocks + 1):
            for _ in range(block_steps):
                site = np.random.randint(size)
                uniform = np.random.random()
                increment = epsilon * input_mask[site]
                update_site(plus, field_plus, pointers, targets, weights,
                            site, uniform, beta, gain, bias + increment)
                update_site(minus, field_minus, pointers, targets, weights,
                            site, uniform, beta, gain, bias - increment)
            mean[block] += plus[readouts].mean() - minus[readouts].mean()
    return mean / (2 * epsilon * len(starts))


def lag_curve(observations, beta, max_lag, input_center):
    """Use all stationary time origins and a fixed centering constant."""
    B = observations[:, 0]
    O = observations[:, 1]
    result = np.zeros(max_lag + 1)
    for lag in range(1, max_lag + 1):
        drop = O[:-lag] - O[lag:]
        result[lag] = beta * np.mean((B[:-lag] - input_center) * drop)
    return result


def run_condition(J, inputs, readouts, *, beta=2.0, gain=1.0, threshold=0.35,
                  epsilon=0.05, burn_sweeps=12, rest_sweeps=200, trials=40,
                  replicates=12, bins_per_sweep=4, horizon_sweeps=4, seed=991, workers=4):
    """Return one full curve and one entropy estimate per independent chain."""
    size = J.shape[0]
    block_steps = max(1, round(size / bins_per_sweep))
    blocks = horizon_sweeps * bins_per_sweep
    n_blocks = rest_sweeps * bins_per_sweep
    stride = n_blocks // trials
    if stride < 1 or n_blocks <= blocks:
        raise ValueError("Resting path must cover all response starts and exceed the horizon.")
    input_mask = np.zeros(size, dtype=np.int8)
    input_mask[inputs] = 1
    # Stationarity makes the expected drop zero for any fixed center.
    input_center = len(inputs) / (1 + np.exp(beta * threshold))
    # Keep fields in float64 to control roundoff during long incremental updates.
    sparse_arrays = J.indptr, J.indices, J.data
    seeds = np.random.SeedSequence(seed).generate_state(2 * replicates).reshape(-1, 2)

    def run_one(index):
        initial = np.full(size, index % 2, dtype=np.int8)
        field = np.asarray(J @ initial.astype(np.float64), dtype=np.float64)
        B_O, entropy, starts, fields = resting_chain(
            initial, field, *sparse_arrays, inputs, readouts, beta, gain, -threshold,
            burn_sweeps * size, block_steps, n_blocks, stride, trials, seeds[index, 0],
        )
        response = paired_response(
            starts, fields, *sparse_arrays, input_mask, readouts, beta, gain, -threshold,
            epsilon, block_steps, blocks, seeds[index, 1],
        )
        half = len(B_O) // 2
        return (response, lag_curve(B_O, beta, blocks, input_center),
                entropy.sum() / (n_blocks * block_steps),
                B_O[:half].mean(axis=0), B_O[half:].mean(axis=0))

    # Compile once before launching threads. Each worker uses a private trajectory.
    values = [run_one(0)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        values.extend(pool.map(run_one, range(1, replicates)))
    response, predictor, entropy, first, last = map(np.asarray, zip(*values))
    return {
        "time": np.arange(blocks + 1) * (block_steps / size),
        "response": response, "predictor": predictor, "entropy": entropy,
        "rest_first": first, "rest_last": last,
    }
