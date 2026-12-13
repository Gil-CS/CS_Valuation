########################################################
# a module for beta and volatility estimation
########################################################

import pandas as pd
import numpy as np
from typing import List, Dict, Literal
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import OLSInfluence

HISTORICAL_STATISTICS_VERSION = 2

#######################################################################
# Function - get_comps_prices_data_indexed_by_date
#######################################################################

def get_comps_prices_data_indexed_by_date(dates_series: pd.Series, pps_series: pd.Series, market_series: pd.Series=None) -> pd.DataFrame:
    """Get the companies prices data indexed by date

    Args:
        dates_series (pd.Series): Companies dates data
        pps_series (pd.Series): Companies prices data
        market_series (pd.Series): Companies index prices data

    Returns:
        pd.DataFrame: Companies prices data indexed by dates, named as "Price" and "Index"
    """

    # Save comp_name for later use
    comp_name = pps_series.name
    
    # Mask the bad NA values
    mask_bad_na = pps_series == "#N/A"
    pps_series = pps_series.mask(mask_bad_na, np.nan)
    dates_series = dates_series.mask(mask_bad_na, np.nan)
    if market_series is not None:
        mask_bad_na = market_series == "#N/A"
        market_series = market_series.mask(mask_bad_na, np.nan)

    # Prepare the data
    prices: pd.Series = pps_series.astype("float64")
    dates_series: pd.Series = dates_series.loc[prices.notna()].dropna().astype("datetime64[ns]")
    market_series: pd.Series = None if not isinstance(market_series, pd.Series) else market_series.loc[prices.notna()].dropna().astype("float64")
    pps_series: pd.Series = prices.loc[prices.notna()].astype("float64")

    # Concatenate the dataframes
    pps_series = pps_series.copy().rename("Price")
    dates_series = dates_series.copy().rename("Date")
    price_df = pd.concat([dates_series, pps_series], axis=1)
    if isinstance(market_series, pd.Series):
        market_series = market_series.copy().rename("Market")
        price_df = pd.concat([price_df, market_series], axis=1)
    
    # Set the index and sort the data
    price_df.set_index("Date", inplace=True)
    price_df.sort_index(inplace=True)

    # Set the column name
    price_df.columns.name = comp_name

    return price_df


########################################################
# get mid week days
########################################################

def get_mid_week_days(
    group: pd.DataFrame
    )->pd.DataFrame:
    """
    returns the historical values at a certain day of a week by a given hierarchy 

    Args:
        group (pd.DataFrame): a df with the historical data of a business week

    Returns:
        pd.DataFrame: the historical data of the chosen day of the week
    """
    # print(group.day_of_week.values)
    tuesday = group[group.day_of_week.values == "Tuesday"]  
    if not tuesday.empty:
        return tuesday.iloc[[0]]
    wednesday = group[group.day_of_week.values == "Wednesday"]  
    if not wednesday.empty:
        return wednesday.iloc[[0]]
    thursday = group[group.day_of_week.values == "Thursday"]  
    if not thursday.empty:
        return thursday.iloc[[0]]
    friday = group[group.day_of_week.values == "Friday"]  
    if not friday.empty:
        return friday.iloc[[0]]
    monday = group[group.day_of_week.values == "Monday"]  
    if not monday.empty:
        return monday.iloc[[0]]

########################################################
# get frequency data
########################################################

def get_frequency_data(price_df: pd.DataFrame, frequency: str, include_market: bool) -> pd.DataFrame:
    # add the date structure columns

    price_df = price_df.copy()
    
    if "Date" not in price_df.columns:
        price_df.reset_index(inplace=True)

    dates = price_df.Date.dt
    price_df["year"] = dates.year if frequency == "Monthly" else dates.isocalendar().year.values
    price_df["month"] = dates.month
    price_df["week"] = dates.isocalendar().week.values
    price_df["day_of_week"] = dates.day_name()
    
    # get the price data
    if frequency == "Monthly":
        price_df = price_df.sort_values("Date", kind="stable")
        if include_market:
            price = price_df.groupby(["year", "month"]).last()[["Date", "Price", "Market"]]     
        else:
            price = price_df.groupby(["year", "month"]).last()[["Date", "Price"]]
    elif frequency == "Weekly":
        grouped = price_df.groupby(["year", "week"])
        grouped_prices = grouped.apply(get_mid_week_days).reset_index(drop=True)
        if include_market:
            price = grouped_prices[["Date", "Price", "Market"]]
        else:
            price = grouped_prices[["Date", "Price"]]
    return price.set_index("Date")


########################################################
# get returns
########################################################

def get_returns(
    price_df: pd.DataFrame,
    include_market: bool = False,
    period: float = 5,
)-> np.ndarray:
    """
    sets the historical return data for volatility estimation. 

    Args:
        price_df (pd.DataFrame): the historical prices and dates.
        include_market (bool): whether the data includes stock + index, or only stock. Defaults to False (only stock).
        frequency (str, optional): the sample frequency daily/weekly/monthly. Defaults to daily.
        period (int, optional): the total time period in years. Defaults to 5.

    Returns:
        np.ndarray: the historical returns to measure volatility or beta.
        If include_market is True, the first column is the stock returns and the second column is the index returns.
    """

    # Save comp_name for later use
    comp_name = price_df.columns.name
    
    # Validate the "Dates" column type
    if not pd.api.types.is_datetime64_any_dtype(price_df.index):
        raise ValueError("The index of price_df must be of datetime type")
        
    # Slice the data to the last period years
    last_date = price_df.index.max()
    mask_in_period = (last_date - price_df.index.to_series()).dt.days / 365 <= period
    price_df = price_df[mask_in_period].copy()
    
    if include_market:
        price = price_df[["Price", "Market"]].to_numpy()
    else:
        price = price_df["Price"].to_numpy()
    
    # get the returns
    returns = np.log(price[1:]/price[:-1])
    
    # Validate the returns are not empty
    if returns.size == 0:
        raise ValueError(f"The returns array of {comp_name} is empty. Please check the input data.")
    
    return returns

########################################################
# remove outliers for volatility estimation
########################################################

def remove_outliers_for_vol(
    returns: np.ndarray,
    n_std: float = 3,
    drop_until_convergence: bool = False,
    return_n_outliers: bool = False,
)-> np.ndarray:
    """
    outputs the returns after outlier removal

    Args:
        returns (np.ndarray): the historical returns.
        n_std (float): the number of standard deviations around the mean to keep in the sample.
        drop_until_convergence (bool): keep dropping outliers until no sample is out of bounds. Defaults to False
        return_n_outliers (bool): return the number of dropped samples. Defaults to False

    Returns:
        np.ndarray: the historical returns after outliers removal
    """
    # estimate the average returns
    n_initial = len(returns)
    
    # if the returns are empty, raise an error
    if n_initial == 0:
        raise ValueError("The returns array is empty. Please check the input data.")
    
    # estimate the average returns
    avg = returns.mean()
    
    # estimate std
    std = returns.std()
    
    # remove outliers
    lower_bound = avg - n_std * std
    upper_bound = avg + n_std * std
    mask_no_outliers = (returns > lower_bound) & (returns < upper_bound)
    returns = returns[mask_no_outliers].copy()
    
    # calculate the number of outliers
    n_after = len(returns)
    n_outliers = n_initial - n_after
    
    # if drop_until_convergence is True, drop outliers until no sample is out of bounds
    if drop_until_convergence:
        while n_initial > n_after:
            n_initial = len(returns)
            avg = returns.mean()
            # estimate st
            std = returns.std()
            # remove outliers
            lower_bound = avg - n_std * std
            upper_bound = avg + n_std * std
            mask_no_outliers = (returns>lower_bound) & (returns<upper_bound)
            returns = returns[mask_no_outliers].copy()
            n_after = len (returns)
            n_outliers += (n_initial - n_after)
    
    if return_n_outliers:
        return returns, n_outliers
    else:
        return returns
    
########################################################
# estimate yearly volatility
########################################################

def estimate_yearly_vol(
    returns: np.ndarray,
    frequency: str = "Daily",
)-> float:
    """
    returns the yearly volatility

    Args:
        returns (np.ndarray): the historical returns.
        frequency (str): the sample frequency daily/weekly/monthly. Defaults to daily.

    Returns:
        float: the yearly volatility
    """
    returns = returns.copy()
    if frequency == "Monthly":
        return returns.std() * 12**0.5
    elif frequency == "Weekly":
        return returns.std() * 52**0.5
    else:
        return returns.std() * 252**0.5
    
########################################################
# get historical volatility
########################################################

def get_historical_vol(
    price_df: pd.DataFrame,
    include_market: bool = False,
    frequency: str = "Daily",
    period: float = 5,
    remove_outliers: bool = False,
    n_std: float = 3,
    drop_until_convergence: bool = False,
    return_n_outliers: bool = False,
    return_std_before_outliers_removal = False
)-> float:
    """
    estimates the historical volatility of a stock price time series

    Args:
        price_df (pd.DataFrame): the historical prices and dates.
        include_market (bool): whether the data includes stock + index, or only stock. Defaults to False (only stock).
        frequency (str, optional): the sample frequency daily/weekly/monthly. Defaults to daily.
        period (int, optional): the total time period in years. Defaults to 5.
        remove_outliers (bool, optional): whether to remove outliers or not. Defaults to True.
        n_std (float, optional): the number of standard deviations around the mean to keep in the sample. Defaults to 3.
        drop_until_convergence (bool): keep dropping outliers until no sample is out of bounds. Defaults to False
        return_n_outliers (bool): return the number of dropped samples. Defaults to False
        return_std_before_outliers_removal (bool, optional): whether to return the std before the outliers removal (only valid if remove_outliers == True). Defaults to False.

    Returns:
        float: the historical volatility
    """
    
    # get the historical returns
    returns = get_returns(
        price_df=price_df,
        period=period,
        include_market=include_market,
    )
    
    vol_before_outliers_removal = estimate_yearly_vol(
        returns=returns,
        frequency=frequency,
    )
    
    if not vol_before_outliers_removal:
        raise ValueError(f"The volatility of {price_df.columns.name} is zero. Please check the input data.")
    
    if remove_outliers:
        returns, n_outliers = remove_outliers_for_vol(
            returns=returns,
            n_std=n_std,
            drop_until_convergence=drop_until_convergence,
            return_n_outliers=True,
        )
        if not returns.size:
            raise ValueError("The returns array after outlier removal is empty. Please check the input data.")

        vol_after_outlier_removal = estimate_yearly_vol(
                returns=returns,
                frequency=frequency,
        )
        
        if return_n_outliers and return_std_before_outliers_removal:
            return vol_after_outlier_removal, vol_before_outliers_removal, n_outliers
        elif return_std_before_outliers_removal:
            return vol_after_outlier_removal, vol_before_outliers_removal
        elif return_n_outliers:
            return vol_after_outlier_removal, n_outliers
        else:
            return vol_after_outlier_removal
    else:
        return vol_before_outliers_removal
    
########################################################
# remove outliers for beta
########################################################

def remove_outliers_for_beta(
    returns: np.ndarray,
    n_beta_resid: float = 3,
    n_cook_D: float = 4,
    drop_until_convergence: bool = False,
    return_n_outliers: bool = False,
)-> np.ndarray:
    """
    outputs the returns after outlier removal

    Args:
        returns (np.ndarray): the historical returns.
        n_beta_resid (float): the number of standardized residuals to keep in the sample.
        n_cook_D (float): the threshold cook distance for defining outliers.
        drop_until_convergence (bool): keep dropping outliers until no sample is out of bounds. Defaults to False
        return_n_outliers (bool): return the number of dropped samples. Defaults to False

    Returns:
        np.ndarray: the historical returns after outliers removal
    """    
    # run initial regression
    x = returns[:, 1]
    y = returns[:, 0]
    
    # add intercept
    X = sm.add_constant(x)  
    
    # fit the model
    model = sm.OLS(y, X).fit()
    
    # get the influence of the model
    influence = OLSInfluence(model)
    cooks_d = influence.cooks_distance[0]
    std_resid = influence.resid_studentized_internal
    
    # get the threshold for the cook distance
    n_initial = len(x)
    cook_thresh = n_cook_D / n_initial
    
    # get the normative influence and residual
    normative_influence = cooks_d < cook_thresh
    normative_residual = np.abs(std_resid) < n_beta_resid
    
    # get the mask for the outliers
    mask_no_outliers = normative_influence & normative_residual
    returns = returns[mask_no_outliers].copy()
    n_after = len(returns)
    n_outliers = n_initial - n_after
    
    # If drop_until_convergence is True, drop outliers until no sample is out of bounds
    if drop_until_convergence:

        # While the number of outliers is greater than 0, drop outliers
        while n_initial > n_after:
            x = returns[:, 1]
            y = returns[:, 0]
            
            # add intercept
            X = sm.add_constant(x)  
            
            # fit the model
            model = sm.OLS(y, X).fit()
            
            # get the influence of the model
            influence = OLSInfluence(model)
            
            # get the cook distance and the standardized residuals
            cooks_d = influence.cooks_distance[0]
            std_resid = influence.resid_studentized_internal
            
            # get the threshold for the cook distance
            n_initial = len(x)
            cook_thresh = n_cook_D / n_initial
            
            # get the mask for the outliers
            normative_influence = cooks_d < cook_thresh
            normative_residual = np.abs(std_resid) < n_beta_resid
            
            # get the mask for the outliers
            mask_no_outliers = normative_influence & normative_residual
            returns = returns[mask_no_outliers].copy()
            n_after = len (returns)
            n_outliers += (n_initial - n_after)
    
    if return_n_outliers:
        return returns, n_outliers
    else:
        return returns

#######################################################################
# Function - estimate_beta
#######################################################################

def estimate_beta(
    returns: np.ndarray,
    return_summary: bool,
)-> float:
    """
    returns the beta

    Args:
        returns (np.ndarray): the historical returns.
        return_summary: (bool) return the regression summary or not.

    Returns:
        float: the beta
    """
    
    # get the independent and dependent variables
    x = returns[:, 1]
    y = returns[:, 0]
    
    # add intercept
    X = sm.add_constant(x)  
    
    # fit the model
    model = sm.OLS(y, X).fit()

    # get the beta
    beta = model.params[1]  # Use index 1 to get the slope (beta) parameter
    
    # return the summary if requested
    if return_summary:
        return beta, model.summary()
    
    return beta

#######################################################################
# Function - get_historical_beta
#######################################################################

def get_historical_beta(
    price_df: pd.DataFrame,
    frequency: str = "Daily",
    period: float = 5,
    remove_outliers: bool = True,
    n_beta: float = 3,
    drop_until_convergence: bool = False,
    return_n_outliers: bool = False,
    return_beta_before_outliers_removal = False,
    return_summary: bool = False
)-> float:
    """
    estimate the historical beta of a stock price time series

    Args:
        price_df (pd.DataFrame): the historical prices and dates.
        frequency (str, optional): the sample frequency daily/weekly/monthly. Defaults to daily.
        period (int, optional): the total time period in years. Defaults to 5.
        remove_outliers (bool, optional): whether to remove outliers or not. Defaults to True.
        n_beta (float, optional): the number of standard deviations around the mean to keep in the sample. Defaults to 3.
        drop_until_convergence (bool): keep dropping outliers until no sample is out of bounds. Defaults to False
        return_n_outliers (bool): return the number of dropped samples. Defaults to False
        return_beta_before_outliers_removal (bool, optional): whether to return the std before the outliers removal (only valid if remove_outliers == True). Defaults to False.
        return_summary (bool): whether to return the regression summary

    Returns:
        float: the historical beta
    """
    
    # get the historical returns
    returns = get_returns(
        price_df=price_df,
        period=period,
        include_market=True,
    )
    
    # estimate the beta
    beta_before_outliers_removal, summary_with_outliers = estimate_beta(
        returns=returns,
        return_summary=True 
    )
    # remove outliers if requested
    if remove_outliers:
        returns = remove_outliers_for_beta(
            returns=returns,
            n_beta_resid=n_beta,
            drop_until_convergence=drop_until_convergence,
            return_n_outliers=True,
        )
        returns, n_outliers = returns
        
        # estimate the beta after the outliers removal
        beta_after_outlier_removal, summary_without_outliers = estimate_beta(
                returns=returns,
                return_summary=True
        )
        
        # Return the specific requested values
        if return_n_outliers and return_beta_before_outliers_removal:
            if return_summary:
                return beta_after_outlier_removal, beta_before_outliers_removal, n_outliers, summary_without_outliers
            return beta_after_outlier_removal, beta_before_outliers_removal, n_outliers
    
        elif return_beta_before_outliers_removal:
            if return_summary:
               return beta_after_outlier_removal, beta_before_outliers_removal, summary_without_outliers
            return beta_after_outlier_removal, beta_before_outliers_removal
    
        elif return_n_outliers:
            if return_summary:
                return beta_after_outlier_removal, n_outliers, summary_without_outliers
            return beta_after_outlier_removal, n_outliers 
    
        elif return_summary:
            return beta_after_outlier_removal, summary_without_outliers
    
    elif return_summary:
        return beta_before_outliers_removal, summary_with_outliers
    
    return beta_before_outliers_removal

########################################################
# unlever beta
########################################################

def unlever_beta(
    beta: float,
    leverage: float = 0,
    tax_rate: float =0 ,
)-> float:
    """
    Unlevers the beta
    """
    if leverage == 0:
        return beta
    return beta/(1 + (1 - tax_rate)*leverage/(1-leverage))

########################################################
# unlever beta
########################################################

def unlever_vol(
    vol: float,
    leverage: float = 0,
)-> float:
    """
    Unlevers the volatility
    """
    return vol * (1-leverage)
