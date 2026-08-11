from typing import Iterable, Union
import numpy as np
import pandas as pd


def simulation_paths_flat_curve(I, n, Dt, r, max_error, sigma, div):
    """Create ``I`` paths of length ``n`` assuming log-normal distribion.

    Args:
        I (int): number of paths
        n (int): length of paths (irrelevant if Dt is an array)
        Dt (int|np.ndarray): time deltas of simulation
        r (float): interest rate
        max_error (float): max discounted mean error of the simulation
        sigma (float): volatility of the underlying asset
        div (float): dividend yield

    Returns:
        np.ndarray: ``I``x``n`` matrix of simulation paths
    """
    """
    The function creates I paths of length n assuming a lognormal distribution.
    r is the risk free rate.
    Dt is the time step interval. Scalar or np.array.
    max_error is the max discounted mean error of the simulation.
    sigma is the volatility of the underlying asset
    """
    changing_dt = isinstance(Dt, (np.ndarray, list, tuple))
    if changing_dt:
        n = len(Dt)
    else:
        assert isinstance(Dt, (float, int))
        Dt = np.ones(n) * Dt

    sim = np.zeros((n + 1, I))
    sim[0] = 1
    print("The simulation error in each simulated path is:")
    for i in range(1, n + 1):
        dt_i = Dt[i - 1]
        error = 1
        count = 0
        while abs(error) >= max_error:
            rand = np.random.standard_normal(I)
            rand = (rand - rand.mean()) / rand.std()
            sim[i] = sim[i - 1] * np.exp((r - div - 0.5 * sigma**2) * dt_i + sigma * np.sqrt(dt_i) * rand)
            error = np.average(sim[i]) * np.exp(-(r - div) * np.sum(Dt[:i])) - 1
            count += 1
        print(i, ".", error, f"iterations={count}")
    return sim


def simulation_paths_from_dates(I, dates, r, max_error, sigma, div):
    """
    The function creates I paths of length n assuming a lognormal distribution.
    r is the risk free rate.
    dates are the np.array/list/tuple of datetime.datetime objects
    max_error is the max discounted mean error of the simulation.
    sigma is the volatility of the underlying asset
    """
    if isinstance(dates, (list, tuple)):
        dates = np.array(dates)
    elif isinstance(dates, pd.Series):
        dates = dates.dt.to_pydatetime()

    def to_years(x):
        return x.days / 365

    to_years_vec = np.vectorize(to_years)

    Dt = to_years_vec(dates[1:] - dates[:-1])

    return simulation_paths_flat_curve(I, None, Dt, r, max_error, sigma, div)


def simulation_paths_forward_rates(
    I: int,
    n: int,
    Dt: Union[Iterable[float], float],
    r: Iterable[float],
    max_error: float,
    sigma: float,
    div: float,
) -> np.array:
    """Create `I` paths of length `n` assuming log-normal distribution.

    The function creates I paths of length n assuming a log-normal distribution.
    r is the forward risk free rates data.
    Dt is the time step interval. Scalar or np.array.
    max_error is the max discounted mean error of the simulation.
    sigma is the volatility of the underlying asset.

    Args:
        I (int): number of paths
        n (int): length of paths (irrelevant if Dt is an array)
        Dt (Iterable[float] | float): time deltas of simulation
        r (Iterable[float]): forward interest rates
        max_error (float): max discounted mean error of the simulation
        sigma (float): volatility of the underlying asset
        div (float): dividend yield

    Returns:
        np.array: `I`x`n` matrix of simulation paths
    """
    changing_dt = hasattr(Dt, "__iter__")
    if changing_dt:
        n = len(Dt)
    else:
        assert isinstance(Dt, (float, int))
        Dt = np.ones(n) * Dt

    sim = np.zeros((n + 1, I))
    sim[0] = 1
    print("The simulation error in each simulated path is:")
    for i in range(1, n + 1):
        dt_i = Dt[i - 1]
        r_i = r[i - 1]
        error = 1
        count = 0
        while abs(error) >= max_error:
            rand = np.random.standard_normal(I)
            rand = (rand - rand.mean()) / rand.std()
            sim[i] = sim[i - 1] * np.exp((r_i - div - 0.5 * sigma**2) * dt_i + sigma * np.sqrt(dt_i) * rand)
            error = np.average(sim[i]) * np.exp(-np.sum((r[:i] - div) * Dt[:i])) - 1
            count += 1
        print(i, ".", error, f"iterations={count}")
    return sim


def simulate_CIR_model(
    spread_0: float, I: int, n: int, sigma: float, time_steps: np.array, a: float, b: float, printer: bool = True
):
    """Function to simulate the CIR model.

    Args:
        spread_0 (float): the initial spread
        I (int): the number of simulations
        n (int): the number of time steps
        sigma (float): the sigma parameter of the CIR model
        time_steps (np.array): the time steps between the coupon payment dates
        a (float): the a parameter of the CIR model
        b (float): the b parameter of the CIR model

    Returns:
        np.array: the simulation data
    """
    # Initialize the simulation with shape (n, I) and the initial spread
    sim = np.zeros((n, I))
    sim[0] = spread_0

    # Simulate the CIR model
    for i in range(1, n):

        # Generate the random numbers with standard normal distribution, and normalize them to ensure mean 0 and std 1
        rand_1 = np.random.standard_normal(size=I // 2)
        rand_1 = (rand_1 - rand_1.mean()) / rand_1.std()
        rand = np.zeros((I))
        rand[: I // 2] = rand_1
        rand[I // 2 :] = -rand_1

        # The current time step
        delta_t = time_steps[i]
        if printer:
            print(f"{i}", end=(", "))

        # Simulate the CIR model in time step i
        sim[i] = sim[i - 1] + a * (b - sim[i - 1]) * delta_t + sigma * np.sqrt(sim[i - 1]) * np.sqrt(delta_t) * rand

    return sim


def simulate_Heston_model(
    var_0: float,
    price_0: float,
    I: int,
    n: int,
    time_steps: np.array,
    kappa: float,
    theta: float,
    chi: float,
    mu: float,
    rho: float,
    printer: bool = True,
):
    """Function to simulate the Heston model.
    The Heston model is a stochastic volatility model that describes the evolution of the asset price and its volatility over time.
    The model is defined by the following stochastic differential equations:
    dS = mu * S * dt + sqrt(V) * S * dW1
    dV = kappa * (theta - V) * dt + chi * sqrt(V) * dW2
    where:
    - S is the asset price
    - V is the volatility
    - mu is the drift of the asset price
    - kappa is the mean reversion speed of the volatility
    - theta is the long-term mean of the volatility
    - chi is the volatility of volatility
    - rho is the correlation between the asset price and the volatility
    - dW1 and dW2 are two correlated Wiener processes, such that dW1 = rho * dW2 + sqrt(1 - rho^2) * dW3 (where dW3 is another Wiener process)
    The function simulates the Heston model using the Euler-Maruyama method.
    The function takes as input the initial spread, the number of simulations, the number of time steps, the time steps between the coupon payment dates,
    the parameters of the Heston model, and whether to print the progress.
    The function returns the simulation for stochastic volatility and the simulation for the asset price.
    The function uses the numpy library to generate random numbers and perform matrix operations.
    The function uses the standard normal distribution to generate the random numbers for the Wiener processes.

    Args:
        var_0 (float): the initial spread
        price_0 (float): the initial price
        I (int): the number of simulations
        n (int): the number of time steps
        time_steps (np.array): the time steps between the coupon payment dates
        kappa (float): the kappa parameter of the Heston model
        theta (float): the theta parameter of the Heston model
        chi (float): the chi parameter of the Heston model
        mu (float): the mu parameter of the Heston model
        rho (float): the rho parameter of the Heston model
        printer (bool, optional): whether to print the progress. Defaults to True.

    Returns:
        np.array: the simulation for stochastic volatility
        np.array: the simulation for the asset price
    """
    # Initialize the simulation with shape (n, I) and the initial spread
    sim_vol = np.zeros((n, I))
    sim_asset = np.zeros((n, I))

    # set the initial values for the simulations
    sim_vol[0] = var_0
    sim_asset[0] = price_0

    # Simulate the Heston model
    for i in range(1, n):

        # Generate the random numbers with standard normal distribution, and normalize them to ensure mean 0 and std 1, for the volatility
        rand_1 = np.random.standard_normal(size=I // 2)
        rand_1 = (rand_1 - rand_1.mean()) / rand_1.std()
        rand_vol = np.zeros((I))
        rand_vol[: I // 2] = rand_1
        rand_vol[I // 2 :] = -rand_1

        # Generate the random numbers with standard normal distribution, and normalize them to ensure mean 0 and std 1, which will later be used to calculate the brownian motion for the asset price
        rand_2 = np.random.standard_normal(size=I // 2)
        rand_2 = (rand_2 - rand_2.mean()) / rand_2.std()
        rand_temp = np.zeros((I))
        rand_temp[: I // 2] = rand_2
        rand_temp[I // 2 :] = -rand_2

        # The current time step
        delta_t = time_steps[i]
        if printer:
            print(f"{i}", end=(", "))

        # Simulate the Heston model stochastic volatility in time step i
        sim_vol[i] = (
            sim_vol[i - 1]
            + kappa * (theta - sim_vol[i - 1]) * delta_t
            + chi * np.sqrt(sim_vol[i - 1]) * np.sqrt(delta_t) * rand_vol
        )

        # Get the brownian motion for the asset price
        rand_asset = rho * rand_vol + np.sqrt(1 - rho**2) * rand_temp

        # Simulate the asset price in time step i
        sim_asset[i] = sim_asset[i - 1] * np.exp(
            (mu - 0.5 * sim_vol[i]) * delta_t + np.sqrt(sim_vol[i] * delta_t) * rand_asset
        )

    return sim_vol, sim_asset


def simulation_with_diffusion_jumps(
    rf: float,
    div: float,
    sigma: float,
    T: float,
    I: int,
    lambda_J: float,
    mu_J: float,
    sigma_J: float,
    n: int,
    time_steps: np.array = None,
) -> np.ndarray:
    """Simulate asset prices with diffusion and jumps.
    The function simulates asset prices using a combination of diffusion and jump processes.
    The asset price follows a geometric Brownian motion with jumps, where the jumps are modeled using a Poisson process.
    The function uses the Euler-Maruyama method to simulate the asset prices over time.
    The function takes as input the initial asset price, the risk-free rate, the dividend yield, the volatility of the asset,
    the time to maturity, the number of simulations, the jump intensity, the jump mean, the jump volatility,
    the number of time steps, and the time steps between the coupon payment dates.
    The function returns the simulated asset prices as a 2D numpy array, where each row represents a time step and each column represents a simulation.
    Args:
        rf (float): risk-free rate
        div (float): dividend yield
        sigma (float): volatility of the asset
        T (float): time to maturity
        I (int): number of simulations
        lambda_J (float): jump intensity
        mu_J (float): jump mean
        sigma_J (float): jump volatility
        n (int): number of time steps
        time_steps (np.array, optional): time steps between the coupon payment dates. Defaults to None.
    Returns:
        np.ndarray: simulated asset prices as a 2D numpy array
    """
    # Initialize the kappa and drift parameters
    kappa = np.exp(mu_J) - 1
    drift = rf - div - lambda_J * kappa - 0.5 * sigma**2
    
    # Initialize the simulation with shape (n, I)
    sim = np.ones((n, I))

    # Get the time steps
    if time_steps is None:
        time_steps = np.ones(n) * (T / n)
    elif isinstance(time_steps, float) or isinstance(time_steps, int):
        time_steps = np.ones(n) * time_steps
    elif len(time_steps) == 1:
        time_steps = np.ones(n) * time_steps[0]
    elif len(time_steps) != n:
        raise ValueError("time_steps must be a scalar or an array of length n")

    for i in range(1, n):
        
        # The current time step
        dt = time_steps[i]

        # Generate the random numbers with standard normal distribution, and normalize them to ensure mean 0 and std 1, for the volatility
        rand = np.random.standard_normal(I)
        rand = (rand - rand.mean()) / rand.std()

        # Get the jump component for non-zero lambda_J
        jump = 0
        if lambda_J != 0:
            # Generate the random Nt from Poisson distribution
            Nt = np.random.poisson(lambda_J * dt)
            if Nt > 0:
                # Generate the random jumps from normal distribution, and sum them
                jump = np.sum(np.random.normal(loc=mu_J - 0.5 * sigma_J**2, scale=sigma_J, size=Nt))

        # Simulate the asset price in time step i
        sim[i] = sim[i - 1] * np.exp(drift * dt + sigma * np.sqrt(dt) * rand + jump)
    return sim