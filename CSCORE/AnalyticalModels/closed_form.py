from typing import Any, Dict, Iterable, Union

import numpy as np
import pandas as pd
import scipy.optimize as spo
from scipy import stats


####################################################################
# Black Scholes valuation model
####################################################################
def bsm_call(S0, K, T, r, sigma, div=0):
    """
    The function returns the Black Scholes value of a call option.
    It receives both vectors and scalars
    
    Args:
        S0 (float|np.ndarray): present value of underlying asset
        K (float|np.ndarray): strike price
        T (float|np.ndarray): time until expiration
        r (float|np.ndarray): risk free rate
        sigma (float|np.ndarray): volatility
        div (float|np.ndarray): dividend yield
    Returns:
        float|np.ndarray: value of the call option
    """
    d1 = (np.log(S0 / K) + (r - div + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    value = S0 * np.exp(-div * T) * stats.norm.cdf(d1, 0.0, 1.0) - K * np.exp(-r * T) * stats.norm.cdf(d2, 0.0, 1.0)
    return value


def bsm_put(S0, K, T, r, sigma, div=0):
    """    The function returns the Black Scholes value of a put option.
    It receives both vectors and scalars
    
    Args:
        S0 (float|np.ndarray): present value of underlying asset
        K (float|np.ndarray): strike price
        T (float|np.ndarray): time until expiration
        r (float|np.ndarray): risk free rate
        sigma (float|np.ndarray): volatility
        div (float|np.ndarray): dividend yield
    Returns:
        float|np.ndarray: value of the put option
    12"""    
    d1 = (np.log(S0 / K) + (r - div + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    value = K * np.exp(-r * T) * stats.norm.cdf(-d2, 0.0, 1.0) - S0 * np.exp(-div * T) * stats.norm.cdf(-d1, 0.0, 1.0)
    return value


def bsm_ND1(S0, K, T, r, sigma, div=0):
    """Normal distribution of d1 in the Black-Scholes model
    Args:
        S0 (float|np.ndarray): present value of underlying asset
        K (float|np.ndarray): strike price
        T (float|np.ndarray): time until expiration
        r (float|np.ndarray): risk free rate
        sigma (float|np.ndarray): volatility
        div (float|np.ndarray): dividend yield
    Returns:
        float|np.ndarray: value of the normal distribution of d1
    """
    d1 = (np.log(S0 / K) + (r - div + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))

    value = stats.norm.cdf(d1, 0.0, 1.0)
    return value


def bsm_ND2(S0, K, T, r, sigma, div=0):
    """Normal distribution of d2 in the Black-Scholes model
    Args:
        S0 (float|np.ndarray): present value of underlying asset
        K (float|np.ndarray): strike price
        T (float|np.ndarray): time until expiration
        r (float|np.ndarray): risk free rate
        sigma (float|np.ndarray): volatility
        div (float|np.ndarray): dividend yield
    Returns:
        float|np.ndarray: value of the normal distribution of d2
    """  
    d1 = (np.log(S0 / K) + (r - div + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    value = stats.norm.cdf(d2, 0.0, 1.0)
    return value


def bsm_Binary(S0, K, T, r, sigma, div=0):
    """Binary option calculation based on the Black Scholes framework

    Args:
        S0 (float|np.ndarray): present value of underlying asset
        K (float|np.ndarray): strike price
        T (float|np.ndarray): time until expiration
        r (float|np.ndarray): risk free rate
        sigma (float|np.ndarray): volatiltiy
        div (float|np.ndarray): dividend yield

    Returns:
        float|np.ndarray: fair value of the option
    """
    d1 = (np.log(S0 / K) + (r - div + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    value = np.exp(-r * T) * stats.norm.cdf(d2, 0.0, 1.0)
    return value


####################################################################
# Warrants
####################################################################


def warrant(S0, K, T, r, sigma, div, N, M):
    """Warrant on a single strike price
    This function calculates the value of a warrant on a single strike price using the Black-Scholes model.
    Args:
        S0 (float|np.ndarray): Present value of the underlying asset
        K (float|np.ndarray): Strike price
        T (float|np.ndarray): Time until expiration
        r (float|np.ndarray): Risk-free interest rate
        sigma (float|np.ndarray): Volatility of the underlying asset
        div (float|np.ndarray): Dividend yield of the underlying asset
        N (float|np.ndarray): Number of warrants
        M (float|np.ndarray): Number of warrants for the strike price
    Returns:
        float|np.ndarray: Value of the warrant on the strike price
    """
    inputs = (S0, K, T, r, sigma, div, N, M)
    w = 0

    w = w + bsm_call(S0, K, T, r, sigma, div)

    def BSW(w, *inputs):
        S0, K, T, r, sigma, div, N, M = inputs
        return (N / (N + M)) * bsm_call((S0 + w * M / N), K, T, r, sigma, div) - w

    X = spo.fsolve(BSW, w, args=inputs)
    return X


def warrant2(S0, K1, K2, T, r, sigma, div, N, M1, M2):
    
    """Warrant on two strike prices
    This function calculates the value of a warrant on two strike prices using the Black-Scholes model.
    Args:
        S0 (float|np.ndarray): Present value of the underlying asset
        K1 (float|np.ndarray): Strike price 1
        K2 (float|np.ndarray): Strike price 2
        T (float|np.ndarray): Time until expiration
        r (float|np.ndarray): Risk-free interest rate
        sigma (float|np.ndarray): Volatility of the underlying asset
        div (float|np.ndarray): Dividend yield of the underlying asset
        N (float|np.ndarray): Number of warrants
        M1 (float|np.ndarray): Number of warrants for strike price 1
        M2 (float|np.ndarray): Number of warrants for strike price 2
    Returns:
        np.ndarray: Value of the warrant on two strike prices
    """
    
    inputs = (S0, K1, K2, T, r, sigma, div, N, M1, M2)
    if not np.isscalar(S0):
        w = np.zeros((2, len(S0)))
    elif not np.isscalar(K1):
        w = np.zeros((2, len(K1)))
    elif not np.isscalar(K2):
        w = np.zeros((2, len(K2)))
    elif not np.isscalar(T):
        w = np.zeros((2, len(T)))
    elif not np.isscalar(r):
        w = np.zeros((2, len(r)))
    elif not np.isscalar(sigma):
        w = np.zeros((2, len(sigma)))
    elif not np.isscalar(div=0):
        w = np.zeros((2, len(div)))
    elif not np.isscalar(N):
        w = np.zeros((2, len(N)))
    elif not np.isscalar(M1):
        w = np.zeros((2, len(M1)))
    elif not np.isscalar(M2):
        w = np.zeros((2, len(M2)))
    else:
        w = np.zeros((2))

    w[0] = w[0] + bsm_call(S0, K1, T, r, sigma, div)
    w[1] = w[1] + bsm_call(S0, K2, T, r, sigma, div)

    def BSW(w, *inputs):
        S0, K1, K2, T, r, sigma, div, N, M1, M2 = inputs
        Z = np.zeros((2))
        Z[0] = (
            N
            / (N + M1)
            * (
                bsm_call((S0 + w[0] * M1 / N + w[1] * M2 / N), K1, T, r, sigma, div)
                - bsm_call((S0 + w[0] * M1 / N + w[1] * M2 / N), K1 + (N + M1) * (K2 - K1) / N, T, r, sigma, div)
            )
            + N
            / (N + M1 + M2)
            * bsm_call((S0 + w[0] * M1 / N + w[1] * M2 / N), K1 + (N + M1) * (K2 - K1) / N, T, r, sigma, div)
            - w[0]
        )
        Z[1] = (
            N
            / (N + M1 + M2)
            * bsm_call((S0 + w[0] * M1 / N + w[1] * M2 / N), K1 + (N + M1) * (K2 - K1) / N, T, r, sigma, div)
            - w[1]
        )
        return Z

    X = spo.fsolve(BSW, w, args=inputs)
    return X


#####################################################################
# Options on futures
#####################################################################
def bsm_call_futures(F, K, T, r, sigma):
    """
    The function returns the Black Scholes value of a call option on a futures contract.
    It receives both vectors and scalars
    """
    d1 = (np.log(F / K) + (0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    value = np.exp(-r * T) * (F * stats.norm.cdf(d1, 0.0, 1.0) - K * stats.norm.cdf(d2, 0.0, 1.0))
    return value


def bsm_put_futures(F, K, T, r, sigma):
    """
    The function returns the Black Scholes value of a put option on a futures contract.
    It receives both vectors and scalars
    """
    d1 = (np.log(F / K) + (0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    value = np.exp(-r * T) * (K * stats.norm.cdf(-d2, 0.0, 1.0) - F * stats.norm.cdf(-d1, 0.0, 1.0))
    return value


#####################################################################
# Greeks
#####################################################################

def delta_call(S0, K, T, r, sigma, div=0):
    """ Delta of a Black-Scholes call option
    This function calculates the delta of a Black-Scholes call option, which is the first derivative
    of the option price with respect to the underlying asset price.
    The delta measures the sensitivity of the option price to changes in the underlying asset price.
    Args:
        S0 : The current price of the underlying asset
        K : The strike price of the option
        T : The time to expiration of the option (in years)
        r : The risk-free interest rate (annualized)
        sigma : The volatility of the underlying asset (annualized)
        div : The dividend yield of the underlying asset (annualized)
    Returns:
        float: The delta of the call option, which is a measure of how much the option price changes with a 1-unit change in the underlying asset price.
    """
    b = r - div
    return bsm_ND1(S0, K, T, r, sigma)* np.exp((b - r) * T)

def delta_put(S0, K, T, r, sigma, div=0):
    """ Delta of a Black-Scholes put option
    This function calculates the delta of a Black-Scholes put option, which is the first derivative
    of the option price with respect to the underlying asset price.
    The delta measures the sensitivity of the option price to changes in the underlying asset price.            
    Args:
        S0 : The current price of the underlying asset
        K : The strike price of the option
        T : The time to expiration of the option (in years)
        r : The risk-free interest rate (annualized)
        sigma : The volatility of the underlying asset (annualized)
        div : The dividend yield of the underlying asset (annualized)
    Returns:
        float: The delta of the put option, which is a measure of how much the option price changes with a 1-unit change in the underlying asset price.
    """
    b = r - div
    value = (bsm_ND1(S0, K, T, r, sigma) - 1) * np.exp((b-r) * T)
    return value

def gamma(S0, K, T, r, sigma, div=0) -> float:
    """ Gamma of a Black-Scholes option
    This function calculates the gamma of a Black-Scholes option, which is the second derivative of the option price with respect to the underlying asset price.
    The gamma measures the rate of change of delta with respect to changes in the underlying asset price.

    Args:
        S0 : The current price of the underlying asset
        K : The strike price of the option
        T : The time to expiration of the option (in years)
        r : The risk-free interest rate (annualized)
        sigma : The volatility of the underlying asset (annualized)
        div : The dividend yield of the underlying asset (annualized)

    Returns:
        float: The gamma of the option, which is a measure of the curvature of the option price with respect to the underlying asset price.
    """
    value = bsm_ND1(S0, K, T, r, sigma, div)*np.exp(-div * T) / (S0 * sigma * np.sqrt(T))
    return value

def vega(S0, K, T, r, sigma, div=0) -> float:
    """ Vega of a Black-Scholes option
    This function calculates the vega of a Black-Scholes option, which is the first derivative of the option price with respect to the volatility of the underlying asset.
    The vega measures the sensitivity of the option price to changes in volatility.

    Args:
        S0 : The current price of the underlying asset
        K : The strike price of the option
        T : The time to expiration of the option (in years)
        r : The risk-free interest rate (annualized)
        sigma : The volatility of the underlying asset (annualized)
        div : The dividend yield of the underlying asset (annualized)

    Returns:
        float: The vega of the option, which is a measure of how much the option price changes with a 1% change in volatility.
    """
    value = S0 * np.exp(-div * T) * bsm_ND1(S0, K, T, r, sigma, div) * np.sqrt(T)
    return value

def theta_call(S0, K, T, r, sigma, div=0) -> float:
    """ Theta of a Black-Scholes call option
    This function calculates the theta of a Black-Scholes call option, which is the first derivative of the option price with respect to time.
    The theta measures the sensitivity of the option price to changes in time to expiration.

    Args:
        S0 : The current price of the underlying asset
        K : The strike price of the option
        T : The time to expiration of the option (in years)
        r : The risk-free interest rate (annualized)
        sigma : The volatility of the underlying asset (annualized)
        div : The dividend yield of the underlying asset (annualized)

    Returns:
        float: The theta of the call option, which is a measure of how much the option price changes with a 1-day change in time to expiration.
    """
    d1 = (np.log(S0 / K) + (r - div + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    value = (
        -S0 * np.exp(-div * T) * stats.norm.pdf(d1, 0.0, 1.0) * sigma / (2 * np.sqrt(T))
        - r * K * np.exp(-r * T) * stats.norm.cdf(-d2, 0.0, 1.0)
        + div * S0 * np.exp(-div * T) * stats.norm.cdf(d1, 0.0, 1.0)
    )
    return value

def theta_put(S0, K, T, r, sigma, div=0) -> float:
    """ Theta of a Black-Scholes put option
    This function calculates the theta of a Black-Scholes put option, which is the first derivative of the option price with respect to time.
    The theta measures the sensitivity of the option price to changes in time to expiration.

    Args:
        S0 : The current price of the underlying asset
        K : The strike price of the option
        T : The time to expiration of the option (in years)
        r : The risk-free interest rate (annualized)
        sigma : The volatility of the underlying asset (annualized)
        div : The dividend yield of the underlying asset (annualized)

    Returns:
        float: The theta of the put option, which is a measure of how much the option price changes with a 1-day change in time to expiration.
    """
    d1 = (np.log(S0 / K) + (r - div + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    value = (
        -S0 * np.exp(-div * T) * stats.norm.pdf(d1, 0.0, 1.0) * sigma / (2 * np.sqrt(T))
        + r * K * np.exp(-r * T) * stats.norm.cdf(-d2, 0.0, 1.0)
        - div * S0 * np.exp(-div * T) * stats.norm.cdf(-d1, 0.0, 1.0)
    )
    return value

def rho_call(S0, K, T, r, sigma, div=0) -> float:
    """ Rho of a Black-Scholes call option
    This function calculates the rho of a Black-Scholes call option, which is the first derivative of the option price with respect to the risk-free interest rate.
    The rho measures the sensitivity of the option price to changes in the risk-free interest rate.

    Args:
        S0 : The current price of the underlying asset
        K : The strike price of the option
        T : The time to expiration of the option (in years)
        r : The risk-free interest rate (annualized)
        sigma : The volatility of the underlying asset (annualized)
        div : The dividend yield of the underlying asset (annualized)

    Returns:
        float: The rho of the call option, which is a measure of how much the option price changes with a 1% change in the risk-free interest rate.
    """
    d1 = (np.log(S0 / K) + (r - div + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    value = K * T * np.exp(-r * T) * stats.norm.cdf(d2, 0.0, 1.0)
    return value

def rho_put(S0, K, T, r, sigma, div=0) -> float:
    """ Rho of a Black-Scholes put option
    This function calculates the rho of a Black-Scholes put option, which is the first derivative of the option price with respect to the risk-free interest rate.
    The rho measures the sensitivity of the option price to changes in the risk-free interest rate.

    Args:
        S0 : The current price of the underlying asset
        K : The strike price of the option
        T : The time to expiration of the option (in years)
        r : The risk-free interest rate (annualized)
        sigma : The volatility of the underlying asset (annualized)
        div : The dividend yield of the underlying asset (annualized)

    Returns:
        float: The rho of the put option, which is a measure of how much the option price changes with a 1% change in the risk-free interest rate.
    """
    d1 = (np.log(S0 / K) + (r - div + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    value = -K * T * np.exp(-r * T) * stats.norm.cdf(-d2, 0.0, 1.0)
    return value