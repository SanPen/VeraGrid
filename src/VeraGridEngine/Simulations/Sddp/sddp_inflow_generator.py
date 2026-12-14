# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import List, Tuple, Union
import numpy as np

from VeraGridEngine.basic_structures import Vec, Mat
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Profiles.scenario import StochasticScenario


def build_markov_regime_transition_matrix(
    n_scenarios: int,
    persistence: float = 0.65,
) -> Tuple[Mat, Vec]:
    """
    Construct a row-stochastic Markov transition matrix ``P`` of shape ``(n_scenarios, n_scenarios)``
    and its stationary probability distribution ``pi`` for ordered hydrological inflow regimes
    (from driest regime ``0`` to wettest regime ``n_scenarios - 1``).

    :param n_scenarios: Number of hydrological regimes / scenarios.
    :param persistence: Diagonal self-transition probability in ``(0, 1)``.
    :return: Tuple ``(transition_matrix, stationary_probabilities)``.
    """
    n_scn: int = max(1, int(n_scenarios))
    if n_scn == 1:
        return np.ones((1, 1), dtype=float), np.ones(1, dtype=float)
    else:
        p_stay: float = float(np.clip(persistence, 1.0 / float(n_scn), 0.98))
        raw_mat: Mat = np.zeros((n_scn, n_scn), dtype=float)
        i: int
        j: int
        for i in range(n_scn):
            raw_mat[i, i] = p_stay
            off_diag_weights: Vec = np.zeros(n_scn, dtype=float)
            for j in range(n_scn):
                if i != j:
                    dist: float = float(abs(i - j))
                    off_diag_weights[j] = np.exp(-0.9 * dist)
                else:
                    pass
            w_sum: float = float(np.sum(off_diag_weights))
            if w_sum > 0.0:
                raw_mat[i, :] += (1.0 - p_stay) * (off_diag_weights / w_sum)
            else:
                raw_mat[i, :] = 1.0 / float(n_scn)

        # Symmetrize / compute stationary distribution by power iteration
        pi: Vec = np.ones(n_scn, dtype=float) / float(n_scn)
        step: int
        for step in range(200):
            pi_next: Vec = pi @ raw_mat
            s_val: float = float(np.sum(pi_next))
            if s_val > 0.0:
                pi = pi_next / s_val
            else:
                break

        return raw_mat, pi


def fit_par_parameters(
    series_1d: Vec,
    period: int = 24,
    ar_order: int = 1,
) -> Tuple[Vec, Vec, Mat]:
    """
    Fit a Periodic Autoregressive ``PAR(p)`` model to a 1D chronological inflow series.

    For each season/period slot ``tau in 0 .. period - 1``, estimates:
    - ``seasonal_mean[tau]``: Periodic mean inflow.
    - ``seasonal_std[tau]``: Periodic standard deviation.
    - ``phi[tau, 0 .. p-1]``: Yule-Walker / least-squares autoregressive coefficients on
      standardized anomalies.

    :param series_1d: 1D historical inflow array of length ``T``.
    :param period: Seasonal cycle length (e.g. 24 hours, 7 days, 12 months, or 52 weeks).
    :param ar_order: Autoregressive lag order ``p >= 1``.
    :return: Tuple ``(seasonal_mean, seasonal_std, phi_matrix)``.
    """
    n_total: int = int(series_1d.size)
    p_len: int = max(1, min(int(period), max(1, n_total)))
    order_p: int = max(1, int(ar_order))

    seasonal_mean: Vec = np.zeros(p_len, dtype=float)
    seasonal_std: Vec = np.zeros(p_len, dtype=float)
    phi_mat: Mat = np.zeros((p_len, order_p), dtype=float)

    if n_total == 0:
        return seasonal_mean, seasonal_std, phi_mat
    else:
        pass

    tau: int
    for tau in range(p_len):
        vals_tau: Vec = series_1d[tau::p_len]
        m_val: float = float(np.mean(vals_tau)) if vals_tau.size > 0 else 0.0
        s_val: float = float(np.std(vals_tau)) if vals_tau.size > 1 else 0.0
        if s_val <= 1e-9:
            s_val = max(1e-6, 0.20 * abs(m_val))
        else:
            pass
        seasonal_mean[tau] = m_val
        seasonal_std[tau] = s_val

    # Standardize series by periodic mean and std
    z_series: Vec = np.zeros(n_total, dtype=float)
    t_idx: int
    for t_idx in range(n_total):
        tau_t: int = t_idx % p_len
        z_series[t_idx] = (series_1d[t_idx] - seasonal_mean[tau_t]) / max(1e-9, seasonal_std[tau_t])

    # Estimate lag coefficients per period slot with ridge regularization for stability
    for tau in range(p_len):
        target_indices: List[int] = [
            idx for idx in range(order_p, n_total) if (idx % p_len) == tau
        ]
        if len(target_indices) >= order_p + 1:
            x_rows: List[List[float]] = list()
            y_vals: List[float] = list()
            row_t: int
            for row_t in target_indices:
                lag_k: int
                x_rows.append([float(z_series[row_t - lag_k]) for lag_k in range(1, order_p + 1)])
                y_vals.append(float(z_series[row_t]))
            x_mat: Mat = np.array(x_rows, dtype=float)
            y_vec: Vec = np.array(y_vals, dtype=float)
            xtx: Mat = x_mat.T @ x_mat + 0.25 * np.eye(order_p, dtype=float)
            xty: Vec = x_mat.T @ y_vec
            coef: Vec = np.linalg.solve(xtx, xty)
            # Enforce stationarity bound sum(|phi|) <= 0.92
            l1_norm: float = float(np.sum(np.abs(coef)))
            if l1_norm > 0.92:
                coef = coef * (0.92 / l1_norm)
            else:
                pass
            phi_mat[tau, :] = coef
        else:
            # Default exponentially decaying positive autocorrelation
            lag_idx: int
            for lag_idx in range(order_p):
                phi_mat[tau, lag_idx] = 0.65 * (0.25 ** lag_idx)

    return seasonal_mean, seasonal_std, phi_mat


def fit_and_generate_par_inflow_scenarios(
    grid: MultiCircuit,
    n_scenarios: int = 3,
    ar_order: int = 1,
    period: int = 24,
    cv: float = 0.25,
    persistence: float = 0.65,
    random_seed: int = 42,
    historical_inflows: Union[Mat, None] = None,
) -> Mat:
    """
    Fit a Periodic Autoregressive ``PAR(p)`` model to historical or baseline reservoir inflows,
    generate ``n_scenarios`` synthetic hydrological regime trajectories (ordered from Dry to Wet),
    populate ``grid.scenarios`` and ``FluidNode.inflow_prof`` across all fluid nodes, and return
    the calibrated ``(n_scenarios, n_scenarios)`` Markov regime transition matrix.

    :param grid: MultiCircuit instance with ``time_profile`` and ``fluid_nodes``.
    :param n_scenarios: Number of stochastic inflow scenarios to generate.
    :param ar_order: Order ``p`` of the Periodic Autoregressive model ``PAR(p)``.
    :param period: Seasonal period length in time steps.
    :param cv: Default coefficient of variation when baseline inflows have zero variance.
    :param persistence: Diagonal Markov regime persistence probability in ``(0, 1)``.
    :param random_seed: Random number generator seed for reproducibility.
    :param historical_inflows: Optional historical inflow matrix of shape ``(T_hist, n_fluid_nodes)`` in m3/s.
    :return: Row-stochastic Markov transition matrix ``P`` of shape ``(n_scenarios, n_scenarios)``.
    """
    n_scn: int = max(1, int(n_scenarios))
    order_p: int = max(1, int(ar_order))
    nt: int = grid.get_time_number()
    n_fluid: int = grid.get_fluid_nodes_number()
    rng: np.random.Generator = np.random.default_rng(int(random_seed))

    trans_mat, stationary_probs = build_markov_regime_transition_matrix(
        n_scenarios=n_scn,
        persistence=persistence,
    )

    if nt == 0:
        return trans_mat
    else:
        pass

    # Configure grid.scenarios and format profiles to 2D (nt, n_scn)
    regime_names: List[str] = list()
    if n_scn == 1:
        regime_names.append("Nominal")
    elif n_scn == 2:
        regime_names.extend(["Dry", "Wet"])
    elif n_scn == 3:
        regime_names.extend(["Dry", "Normal", "Wet"])
    else:
        s_i: int
        for s_i in range(n_scn):
            q_pct: int = int(round(100.0 * (float(s_i) + 0.5) / float(n_scn)))
            regime_names.append(f"Hydro Regime P{q_pct:02d}")

    new_scenarios: List[StochasticScenario] = list()
    scn_idx: int
    for scn_idx in range(n_scn):
        new_scenarios.append(
            StochasticScenario(
                name=regime_names[scn_idx],
                probability=float(stationary_probs[scn_idx]),
            )
        )
    grid.scenarios = new_scenarios

    if n_fluid == 0:
        return trans_mat
    else:
        pass

    # Quantile z-shifts for regimes (from driest to wettest) plus correlated AR(p) innovations
    if n_scn == 1:
        regime_z_shifts: Vec = np.zeros(1, dtype=float)
    else:
        regime_z_shifts = np.linspace(-1.35, 1.35, n_scn)

    m_idx: int
    for m_idx in range(n_fluid):
        fn = grid.fluid_nodes[m_idx]
        if (
            historical_inflows is not None
            and historical_inflows.ndim == 2
            and m_idx < historical_inflows.shape[1]
            and historical_inflows.shape[0] > 0
        ):
            base_series: Vec = np.asarray(historical_inflows[:, m_idx], dtype=float)
        else:
            existing_arr: np.ndarray = fn.inflow_prof.toarray()
            if existing_arr.ndim == 2 and existing_arr.shape[0] == nt and existing_arr.shape[1] > 0:
                base_series = np.asarray(existing_arr[:, 0], dtype=float).copy()
            elif existing_arr.ndim == 1 and existing_arr.shape[0] == nt:
                base_series = np.asarray(existing_arr, dtype=float).copy()
            else:
                base_series = np.full(nt, float(fn.inflow), dtype=float)

        seasonal_mean, seasonal_std, phi_mat = fit_par_parameters(
            series_1d=base_series,
            period=period,
            ar_order=order_p,
        )
        p_len: int = int(seasonal_mean.size)

        # Ensure minimum variability proportional to cv * mean when input series is flat
        tau_i: int
        for tau_i in range(p_len):
            min_std: float = float(cv) * abs(float(seasonal_mean[tau_i]))
            if seasonal_std[tau_i] < min_std:
                seasonal_std[tau_i] = min_std
            else:
                pass

        inflow_2d: Mat = np.zeros((nt, n_scn), dtype=float)
        w_idx: int
        for w_idx in range(n_scn):
            z_shift: float = float(regime_z_shifts[w_idx])
            z_hist: Vec = np.full(nt + order_p, z_shift, dtype=float)
            t_step: int
            for t_step in range(nt):
                tau_slot: int = t_step % p_len
                ar_sum: float = 0.0
                lag_k: int
                for lag_k in range(order_p):
                    ar_sum += float(phi_mat[tau_slot, lag_k]) * (
                        float(z_hist[t_step + order_p - 1 - lag_k]) - z_shift
                    )
                phi_total: float = float(np.sum(np.square(phi_mat[tau_slot, :])))
                innov_scale: float = float(np.sqrt(max(0.05, 1.0 - phi_total))) * 0.35
                eps_t: float = float(rng.normal(0.0, innov_scale))
                z_t: float = z_shift + ar_sum + eps_t
                z_hist[t_step + order_p] = z_t
                inflow_val: float = float(seasonal_mean[tau_slot]) + float(seasonal_std[tau_slot]) * z_t
                inflow_2d[t_step, w_idx] = max(0.0, inflow_val)

        if n_scn == 1:
            fn.inflow_prof.set(inflow_2d[:, 0])
        else:
            fn.inflow_prof.set(inflow_2d)

    for from_idx, from_scenario in enumerate(grid.scenarios):
        for to_idx, to_scenario in enumerate(grid.scenarios):
            from_scenario.transition_probabilities.add_object(
                api_object=to_scenario, val=float(trans_mat[from_idx, to_idx]))
    return trans_mat
