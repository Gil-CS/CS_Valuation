import datetime as dt

import numpy as np
import pandas as pd
from typing import Union

import CSCORE.Data.API.fetchers as ftch

#################################################################
# Functions
#################################################################

def get_rfs(
    times: Union[float, list[float]],
    denoms: Union[str, list[str]],
    dates: Union[str, pd.Timestamp, list[str], list[pd.Timestamp]],
) -> tuple[pd.DataFrame, dict[str, dict[str, list[float]]]]:
    """Get the risk free rate by currency date and tenor.
    Can use either a single time, denom and date, or 3 iterables of same size of the times, denoms and dates.

    Args:
        times (float|iterable[float]): tenors
        denoms (denomination|iterable): currencies (3 ISO letters)
        dates (dt.date|dt.datetime|pd.Timestamp|iterable[]): dates

    Returns:
        float|iterable[float]: interpolated point(s) on the curve(s)
    """
    
    ########### Enforce input types ###########
    
    if not isinstance(denoms, str):
        bools = [not isinstance(d, str) for d in denoms]
        if any(bools):
            raise TypeError("All elements of denoms must be strings.")

    if not isinstance(dates, (str, pd.Timestamp, list)):
        bools = [not isinstance(d, (str, pd.Timestamp)) for d in dates]
        if any(bools):
            raise TypeError("All elements of dates must be strings or pd.Timestamp.")
    
    if not isinstance(times, (float, list, int)):
        bools = [not isinstance(t, (float, int)) for t in times]
        if any(bools):
            raise TypeError("All elements of times must be float or int.")
    
    ############ Handle input values ############
    
    if isinstance(dates, list):
        dates_timestamp = pd.to_datetime(dates)
        dates = ",".join([d.strftime("%Y-%m-%d") for d in dates_timestamp])

    elif isinstance(dates, pd.Timestamp):
        dates = dates.strftime("%Y-%m-%d")

    ############## Fetch data from API ##########
    df = ftch.get_yield_curve_from_CSDB(dates=dates, denomination=denoms)
    df = df.pivot_table(index=['denomination', 'date'], columns='tenor', values='interest_rate')

    
    ############# Calculate risk free rates ##########
    
    # Create a dictionary to hold the risk free rates
    rfs = {c: {d: None} for c, d in df.index}
    
    # Iterate through the DataFrame and calculate the risk free rates
    for (denom, date), row in df.iterrows():
        
        # Ensure the row is not empty and contains valid data
        row = row.dropna()
        if row.empty:
            continue

        # Interpolate the interest rates for the given times and store in a DataFrame, and store it in the dictionary
        rfs[denom][date] = (
            pd.DataFrame(
                np.interp(times, row.index, row.values) / 100,
                index=times if isinstance(times, list) else [times],
                columns=["interest_rate"],
            )
            .rename_axis("tenor")
            .reset_index(drop=False)
        )

        # Add columns for denomination and date
        rfs[denom][date]["denomination"] = denom
        rfs[denom][date]["date"] = date

    # Concatenate all risk free rates into a single DataFrame
    rfs_df = pd.concat(
        [rfs[c][d] for c in rfs for d in rfs[c]],
        axis=0,
        ignore_index=True,
    )

    return rfs_df.at[0, "interest_rate"] if len(rfs_df) == 1 else rfs_df.pivot(
        index=["denomination", "date"], columns="tenor", values="interest_rate"
    )


def get_rf_curve(
    denom: Union[str, list[str]] = None,
    dates: Union[str, pd.Timestamp, list[str], list[pd.Timestamp]] = None,
    start_date: Union[str, pd.Timestamp] = None,
    end_date: Union[str, pd.Timestamp] = None,
) -> Union[pd.Series, pd.DataFrame]:
    """Get rf curve or curves for a given denomination and a single or multiple dates.

    Args:
        denom (str): denomination of country (2 ISO letters) or denomination (3 ISO letters).
        dates ('all'|date type|iterable[dates type]): date or dates to get curve for. 'all' for all existing dates.

    Raises:
        KeyError: if any of given dates are not in the database.

    Returns:
        pd.Series|pd.DataFrame: Series with date as index and yield as value, or DataFrame with dates as index and currencies as columns.
    """
    ########### Enforce input types ###########
    
    if not isinstance(denom, str):
        bools = [not isinstance(d, str) for d in denom]
        if any(bools):
            raise TypeError("All elements of denom must be strings.")

    if not isinstance(dates, (str, pd.Timestamp, list)):
        bools = [not isinstance(d, (str, pd.Timestamp)) for d in dates]
        if any(bools):
            raise TypeError("All elements of dates must be strings or pd.Timestamp.")
        
    if not isinstance(start_date, (str, pd.Timestamp)) and start_date is not None:
        raise TypeError("start_date must be a string or pd.Timestamp.")
    
    if not isinstance(end_date, (str, pd.Timestamp)) and end_date is not None:
        raise TypeError("end_date must be a string or pd.Timestamp.")  
    
    ############ Handle input values ############
    if dates:
        if isinstance(dates, list):
            dates_timestamp = pd.to_datetime(dates)
            dates = ",".join([d.strftime("%Y-%m-%d") for d in dates_timestamp])
            
        elif isinstance(dates, pd.Timestamp):
            dates = dates.strftime("%Y-%m-%d")
            
    else:
        if start_date:
            start_date = pd.to_datetime(start_date).strftime("%Y-%m-%d")
        if end_date:
            end_date = pd.to_datetime(end_date).strftime("%Y-%m-%d")

    
    ################## Fetch data from API ##################
    df = ftch.get_yield_curve_from_CSDB(dates=dates, denomination=denom, end_date=end_date, start_date=start_date)
    df = df.pivot_table(index=['denomination', 'date'], columns='tenor', values='interest_rate')


    return df.iloc[0] if len(df) == 1 else df