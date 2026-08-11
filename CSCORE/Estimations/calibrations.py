from typing import Iterable, Tuple, Union, Callable

import numpy as np
import pandas as pd
import scipy.optimize as opt


def neg_log_likelihood_OU(params: Tuple[float], data: Iterable[float], dt: Union[float, Iterable[float]]) -> float:
    """compute the negative log-likelihood of the Ornstein-Uhlenbeck process.
    The Ornstein-Uhlenbeck process is a stochastic process that describes the
    evolution of a variable over time, where the variable tends to revert to a
    long-term mean (mu) at a rate determined by the parameter theta. The
    process has a volatility parameter (sigma) that determines the randomness
    of the process.
    The negative log-likelihood function is used to estimate the parameters of
    the process by finding the parameter values that minimize the negative
    log-likelihood. The function takes the parameters (theta, mu, sigma), the
    data (observations of the process), and the time step (dt) as inputs.
    It calculates the negative log-likelihood by iterating through the data
    points and computing the likelihood of each observation given the
    parameters and the previous observation. The function returns the total
    negative log-likelihood value.

    Args:
        params (Tuple[float]): A tuple containing the parameters of the OU process:
            - theta: The rate of mean reversion.
            - mu: The long-term mean level.
            - sigma: The volatility parameter.
        data (Iterable[float]): The observed data points of the process.
        dt (Union[float, Iterable[float]]): The time step between observations.
        If a single float is provided, it is used for all observations.
        If an iterable is provided, it should have the same length as data.

    Returns:
        float: The negative log-likelihood value for the given parameters and data.
    Raises:
        ValueError: If the length of dt does not match the length of data when dt is iterable.
        ValueError: If any of the parameters (theta, mu, sigma) are not positive.
        ValueError: If the variance term becomes non-positive during calculation.
    """
    theta, mu, sigma = params
    # Enforce positivity for theta and sigma
    if theta <= 0 or sigma <= 0:
        return np.inf

    # Check if dt is a single float
    if not ((isinstance(dt, float)) or (isinstance(dt, int))):
        # The data type is iterable
        if len(dt) != len(data):
            raise ValueError("Length of dt must match length of data.")

    else:
        dt = np.full(len(data), dt)

    n = len(data) - 1
    nll = 0.0

    for i in range(n):
        exp_term = np.exp(-theta * dt[i])
        var_term = (sigma**2 / (2 * theta)) * (1 - np.exp(-2 * theta * dt[i]))

        # Guard against non-positive variance
        if var_term <= 0:
            return np.inf

        mean_i = mu + (data[i] - mu) * exp_term
        nll += 0.5 * np.log(2 * np.pi * var_term) + 0.5 * ((data[i + 1] - mean_i) ** 2) / var_term
    return nll


def MLE_parameters_from_negative_log_likelihood(
    params: Tuple[float], neg_log_likelihood_func: Callable, args: tuple, bounds: list = None
) -> Tuple[float]:
    """
    This function performs optimization to find the maximum likelihood estimates (MLE) of the parameters
    of a given model using the provided negative log-likelihood function.
    The function takes an initial guess for the parameters, the negative log-likelihood function,
    additional arguments for the function, and optional bounds for the parameters.

    Args:
        params (Tuple[float]): The initial guess for the parameters to be optimized.
        neg_log_likelihood_func (Callable): The negative log-likelihood function to be minimized.
        args (tuple): Additional arguments to be passed to the negative log-likelihood function.
        bounds (list, optional): Bounds for the parameters. Each bound should be a tuple (min, max).
            If None, no bounds are applied. Defaults to None.

    Raises:
        ValueError: If the optimization fails.

    Returns:
        Tuple[float]: The result of the optimization, including:
            - x: The optimized parameters.
            - fun: The value of the negative log-likelihood function at the optimized parameters.
            - success: Boolean indicating if the optimization was successful.
            - message: A message describing the optimization result.
    """

    bounds = bounds if bounds is not None else [(None, None)] * len(params)

    result = opt.minimize(
        neg_log_likelihood_func, params, args=args, method="L-BFGS-B", bounds=bounds
    )

    if not result.success:
        raise ValueError("Optimization failed: " + result.message)

    return result