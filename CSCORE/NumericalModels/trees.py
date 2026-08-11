from typing import Any, Dict, Iterable, Union
import numpy as np
import pandas as pd
import scipy.optimize as spo
from scipy import stats
from math import exp, sqrt


def Call_binom(S0, X, T, r, sigma, div, n):
    """
    The function calculates the value of a european call option using the Cox Ross Rubenstein binomial tree method
    Inputs:
        1. S0 as float - the value of the underlying asset at time zero
        2. X as float - the strike price of the option
        3. T as float - the time until the option expires
        4. sigma as float - the volatility of the underlying asset
        5. div as float - the dividend yield
        6. n as integer - the numnber of time steps through the tree
    """

    dt = T / n  # time step
    u = exp(sigma * sqrt(dt))  # up movement
    d = 1 / u  # down movement
    p = (exp((r - div) * dt) - d) / (u - d)  # risk neutral probability for up movement
    q = 1 - p  # risk neutral probability for down movement
    DF = exp(-r * dt)  # discount factor

    # vector containing the option value at each node - starting at tree leaf
    option_value = np.maximum((S0 * u ** np.arange(n + 1)) * d ** (n - np.arange(n + 1)) - X, 0)

    # Go backwords in the tree from leaves to root
    for j in range(n, 0, -1):
        new_option_value = (p * option_value[1 : j + 1] + q * option_value[0:j]) * DF
        option_value = new_option_value

    return option_value[0]


def moment_match_multi_var_simulation(Matrix, Corr):
    """
    The funciton recieves a matrix of independently drawn variables and a correlation matrix and outputs
    an adjusted matrix, so that the variables will satisfy the correlation matrix
    Inputs:
        1. Matrix as 2D array - a matrix containing the data
        2. Corr as 2D array - the correlation matrix.
    """

    Chol1 = np.linalg.cholesky(
        Corr.transpose()
    )  # ________________________________run a cholesky factorization on the correlation matrix
    Chol = np.linalg.cholesky(
        np.cov(Matrix.transpose())
    )  # _______________________run a cholesky factorization on the data
    inv_chol = np.linalg.inv(
        Chol
    )  # ______________________________________________find the invesrse matrix for the correlation matrix'cholesky factorization
    Matrix = np.dot(
        Matrix, inv_chol.transpose()
    )  # ________________________________match the data to independent variables
    return np.dot(
        Matrix, Chol1.transpose()
    )  # ___________________________________#match the data to the defined correlation matrix


def ESOP_binom(S0, X, T, r, sigma, div, n, vest=0, thresh=2, window=None):
    """Get the value of an American employee stock option using the Cox Ross Rubenstein binomial tree method

    Args:
        S0 (float|array-like of floats): value(s) of underlying asset at time zero
        X (float): strike price of the option
        T (float): time until the option expires
        r (float): risk free rate
        sigma (float): volatility of the underlying asset
        div (float): the dividend yield
        n ([int]): the number of time steps through the tree
        vest (float, optional): the contractual time until the option vests. Defaults to 0.
        thresh (float, optional): an early exercise threshold in terms of either intrinsic value or moneyness:
            a. if thresh<1 then the option will get exercised given that its intrinsic value is greater than thresh*its Black Scholes value
            b. if thresh>1 then the option will get exercised given that the value of underlying asset is greater than thresh*X.
            Defaults to 2.
        window (bool array-like, optional): boolean array of length n, specifying when may the option holder exercise the option. Defaults to "can always exercise".

    Returns:
        float: value of stock option.
    """
    if window is None:
        window = np.ones((n + 1))  # By default, exercise is always possible

    S0 = np.array(S0)  # make array-like to array, make scalars to single-item array
    assert S0.ndim in (0, 1)  # 1-dim array or single-item

    dt = T / n  # time step
    u = np.exp(sigma * np.sqrt(dt))  # up movement
    d = 1 / u  # down movement
    p = (np.exp((r - div) * dt) - d) / (u - d)  # risk neutral probability for up movement
    q = 1 - p  # risk neutral probability for down movement
    DF = np.exp(-r * dt)  # discount factor

    range_vec = np.arange(n + 1)
    if S0.ndim == 1:  # Deal with multiple S0 input (array)
        range_vec = range_vec.reshape(-1, 1)
    range_vec_rev = range_vec[::-1]
    stock_value = S0 * (u**range_vec) * (d**range_vec_rev)
    option_value = np.maximum(stock_value - X, 0)  # setting the terminal value of the tree

    for j in range(n - 1, -1, -1):  # going backwards through the tree
        range_vec = range_vec[:-1]
        range_vec_rev = range_vec_rev[1:]
        stock_value_j = S0 * (u**range_vec) * (d**range_vec_rev)
        option_value_j = stock_value_j - X

        prev_option_value = option_value
        # Effectively, in every iteration j we only care about cells up to j, i.e. one less cell.
        option_value = (p * prev_option_value[1:] + q * prev_option_value[:-1]) * DF

        if window[j] * (j + 1) * dt > vest:  # The option has vested.
            if div > 0:
                # early ex if its optimal for esop holder to exercise due to dividends
                mask_optimal_early_ex = option_value_j > option_value
                option_value[mask_optimal_early_ex] = option_value_j[mask_optimal_early_ex]
            if thresh > 1:  # for thresh > 1, early exercise based on factor of X, check moneyness condition
                mask = stock_value_j > thresh * X
            else:  # thresh < 1, early exercise based on factor of (S-X/Call)
                mask = option_value_j > thresh * bsm_call(stock_value_j, X, T - j * dt, r, sigma, div)
            option_value[mask] = option_value_j[mask]

    return option_value[0]


def convertible_debt_binom(
    sigma: float,
    rf: float,
    dt: float,
    div: float,
    s0: float,
    default_intensity: float,
    redemption_threshold: float,
    face_value: float,
    recovery_rate: float,
    force_conversion_thresh: float,
    days_vector: Iterable[pd.Timestamp],
    cumulative_interest_vector: Iterable[float],
    company_redemption_factor: Iterable[float],
    verbose: bool = True,
) -> Dict[str, Any]:
    """Binomial model for calculating convertible debt.

    Args:
        sigma (float): Volatility of underlying asset.
        rf (float): Risk free rate.
        dt (float): Time delta.
        div (float): Dividend yield for underlying asset.
        s0 (float): Beginning price for underlying asset.
        default_intensity (float): Default intensity (lambda).
        redemption_threshold (float): Redemption threshold value for company redemption of debt.
            Assumes redemption in cash multiplied by `company_redemption_factor`.
        face_value (float): Face value of debt.
        recovery_rate (float): Recovery rate in case of default out of 1.
        force_conversion_thresh (float): Force conversion threshold - to underlying asset.
        days_vector (Iterable[pd.Timestamp]): vector of dates of time steps.
        cumulative_interest_vector (Iterable[float]): Cumulative interest corresponding to `days_vector`.
        company_redemption_factor (Iterable[float]): Factor in case company forces redemption of debt.
            Calculated as `factor` * `face_value`. Enabled only when `factor` is not np.nan.
        verbose (bool, optional): Verbose. Defaults to True.

    Raises:
        ValueError: `sigma` ** 2 <= `default_intensity`, leads to math error.
        ValueError: `days_vector`, `cumulative_interest_vector` and `company_redemption_factor`
            are of different lengths.

    Returns:
        Dict[str, Any]: Results dictionary:
        {
            result (float): present value of debt.
            underlying (np.array, dtype=float): underlying asset value tree.
            derivative (np.array, dtype=float): debt value tree.
            decision (np.array, dtype=object): decision tree for each node.
            n_coupon_payments (int): number of coupon payments in model, for verification purposes.
        }
    """
    if sigma**2 - default_intensity <= 0:
        raise ValueError(f"sigma^2 must be larger than default_intensity. {sigma ** 2 - default_intensity=}")

    if not (len(days_vector) == len(cumulative_interest_vector) == len(company_redemption_factor)):
        raise ValueError(
            f"Got different lengths for days_vector, cumulative_interest_vector, company_redemption_factor."
        )

    n = len(days_vector)

    u = np.exp(np.sqrt((sigma**2 - default_intensity) * dt))
    d = 1 / u

    p_u = (np.exp((rf - div) * dt) - d * np.exp(-default_intensity * dt)) / (u - d)
    p_d = (u * np.exp(-default_intensity * dt) - np.exp((rf - div) * dt)) / (u - d)
    p_default = 1 - p_u - p_d

    discount_factor = np.exp(-rf * dt)

    if verbose:
        print("Creating empty data structures...")
    tree_underlying = np.empty((n, n))
    tree_underlying[:, :] = np.nan
    tree_deriv = tree_underlying.copy()
    tree_decision = np.empty((n, n), dtype=object)
    tree_decision[:, :] = ""

    tree_underlying[0, 0] = s0

    if verbose:
        print("Building underlying stock value tree...")
    # Fill in underlying tree
    for i in range(1, n):
        if verbose and i % 100 == 0:
            mark = "*" if (i % 1000 == 0) else "-"
            print(mark, end="", flush=True)
        tree_underlying[:i, i] = tree_underlying[:i, i - 1] * u  # Value from previous col, * U
        tree_underlying[i, i] = tree_underlying[i - 1, i - 1] * d  # Value from previous col, previous row, * D

    # Fill in derivative and decision trees' leaves
    if verbose:
        print("\nBuilding derivative value tree")
    i = n - 1
    tree_decision[: i + 1, i] = "Edge case"
    tree_deriv[: i + 1, i] = face_value + cumulative_interest_vector[i]  # dividend payment

    # For sanity check
    number_of_div_payments = 0

    # Fill in derivative and decision trees (inner nodes)
    for i in range(n - 2, -1, -1):
        if verbose and (n - i) % 100 == 0:
            mark = "*" if ((n - i) % 1000 == 0) else "-"
            print(mark, end="", flush=True)
        div_payment = 0
        if cumulative_interest_vector[i + 1] < cumulative_interest_vector[i]:
            number_of_div_payments += 1
            div_payment = cumulative_interest_vector[i]

        # Calc hold value
        hold = (
            +p_u * tree_deriv[: i + 1, i + 1]  # Up
            + p_d * tree_deriv[1 : i + 2, i + 1]  # Down
            + p_default * recovery_rate * face_value  # Default
        ) * discount_factor

        # Calc cash redemption value
        redemption_factor = company_redemption_factor[i]
        if not pd.isna(redemption_factor):
            redemption = redemption_threshold * redemption_factor + cumulative_interest_vector[i]
        else:
            redemption = np.inf

        # Force conversion value
        if days_vector[i] - pd.Timedelta(365 * 2, "D") > pd.Timestamp(2017, 11, 22):
            force_conversion = tree_underlying[: i + 1, i].copy() + cumulative_interest_vector[i]
            force_conversion[tree_underlying[: i + 1, i] < force_conversion_thresh] = np.inf
        else:
            force_conversion = np.inf * np.ones_like(hold)

        # Calc conversion value
        if days_vector[i] - pd.Timedelta(365 * 2, "D") > pd.Timestamp(2017, 11, 22):
            conversion = (face_value + cumulative_interest_vector[i]) / face_value * tree_underlying[: i + 1, i]
        else:
            conversion = -np.inf * np.ones_like(hold)

        # Conversion by holder
        mask_conversion = conversion > np.minimum(np.minimum(redemption, hold), force_conversion)
        tree_decision[: i + 1, i][mask_conversion] = "Conversion"
        tree_deriv[: i + 1, i][mask_conversion] = conversion[mask_conversion]

        # Redemption by company
        mask_redemption = (~mask_conversion) & (redemption < hold) & (redemption < force_conversion)
        tree_decision[: i + 1, i][mask_redemption] = "Redemption"
        tree_deriv[: i + 1, i][mask_redemption] = redemption

        # Hold
        mask_hold = (~mask_conversion) & (hold <= redemption) & (hold < force_conversion)
        tree_decision[: i + 1, i][mask_hold] = "Hold"
        tree_deriv[: i + 1, i][mask_hold] = hold[mask_hold] + div_payment

        # Force conversion by company
        mask_force_conversion = ~(mask_conversion | mask_redemption | mask_hold)
        tree_decision[: i + 1, i][mask_force_conversion] = "Force conversion"
        tree_deriv[: i + 1, i][mask_force_conversion] = force_conversion[mask_force_conversion]
    if verbose:
        print()

    return {
        "result": tree_deriv[0, 0],
        "underlying": tree_underlying,
        "derivative": tree_deriv,
        "decision": tree_decision,
        "n_coupon_payments": number_of_div_payments,
    }