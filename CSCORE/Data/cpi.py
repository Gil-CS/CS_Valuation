from copy import copy
import datetime as dt

import numpy as np
import pandas as pd
import requests
from dateutil.relativedelta import relativedelta
from xml.etree import ElementTree as et

from importlib.resources import files

########################################################################
# Global Variables
########################################################################

# Paths
# __CPI_CACHE__ = '../__utils__/tabular_data/cpi_ILS.csv'

# def get_adjustments_boi(dates, denominations):
#     """Get adjustments of given denominations in given dates, based on Bank of Israel API

#     Args:
#         dates (iterable[dt.date|dt.datetime]): array or series of CONSECUTIVE dates (delta of 1 month), for each date, get adjustment with respect to previous month
#         denominations (iterable[str]): iterable of strings of denominations, format of 'USD/ILS'.

#     Raises:
#         NotImplementedError: CPI is not implemented currently

#     Returns:
#         pd.DataFrame: dataframe of adjustments with dates as index, denominations as columns.
#     """
#     currency_codes = {
#         'USD': '01',
#         'GBP': '02',
#         'CHF': '05',
#         'CAD': '06',
#         'AUD': '18',
#         'EUR': '27',
#     }

#     # Explanation can be found in https://www.boi.org.il/he/Markets/Pages/explainxml.aspx
#     # Example - http://www.boi.org.il/currency.xml?rdate=20130103
#     base_url = 'http://www.boi.org.il/currency.xml?rdate={0}'

#     prev_month = min(dates) - relativedelta(months=1)
#     dates = [prev_month] + sorted(dates)
#     fx = pd.DataFrame(index=dates, columns=denominations, dtype=float)

#     query_currencies = set()
#     for denom in denominations:
#         query_currencies.add(denom.split('/')[0])
#         query_currencies.add(denom.split('/')[1])
#     query_currencies.discard('ILS')
#     if 'CPI' in query_currencies or 'CPI+' in query_currencies:
#         raise NotImplementedError('No support for CPI!')


#     for date in dates:

#         query_date = date
#         weekday = query_date.weekday()  # Monday is 0 and Sunday is 6. Saturday and Sunday lead to error.
#         if weekday == 5:
#             query_date -= dt.timedelta(days=1)
#         elif weekday == 6:
#             query_date -= dt.timedelta(days=2)
#         print(weekday, query_date, date)

#         # Query all currencies from BOI API
#         query_failed = True
#         trials = 0
#         while query_failed:
#             response = requests.get(base_url.format(query_date.strftime('%Y%m%d')))
#             xtree = et.fromstring(response.content.decode())
#             query_failed = xtree.find('CURRENCY') is None  # query fails in holidays
#             print('-' * 10)
#             print(trials, base_url.format(query_date.strftime('%Y%m%d')))
#             print(response.content.decode())
#             query_date -= dt.timedelta(days=1)
#             trials += 1
#             if trials >= 10 and query_failed:
#                 raise ConnectionError('Failed to get currency data from BOI for 10 trials in a row.')

#         date_values = {}
#         for node in xtree.findall('CURRENCY'):
#             currency = node.find('CURRENCYCODE').text
#             if currency in query_currencies:
#                 date_values[currency] = float(node.find('RATE').text)

#         for denom in denominations:
#             curr1, curr2 = denom.split('/')
#             if curr1 == curr2:
#                 fx.at[date, denom] = 1.0
#             elif curr2 == 'ILS':
#                 fx.at[date, denom] = date_values[curr1]
#             elif curr1 == 'ILS':
#                 fx.at[date, denom] = date_values[curr2] ** -1
#             else:
#                 fx.at[date, denom] = date_values[curr1] * (date_values[curr2] ** -1)

#     adjustments = pd.DataFrame(data=fx.values[1:] / fx.values[:-1], columns=fx.columns,
#                                index=fx.index[1:])
#     adjustments -= 1.0
#     return adjustments


# def get_cpi_rates(dates):
#     """Get CPI changes for given months from LAMAS(CBS). Note there is a shift of one month.

#     Args:
#         dates (iterable[dt.date|dt.datetime|pd.Timestamp]): Months to get CPI for

#     Raises:
#         KeyError: Any of given dates had "day" different than 1 (first of month).
#         KeyError: Unknown query problem - dates not in cache.
#         KeyError: Missing CPI for some dates (probably future dates).

#     Returns:
#         pd.Series[float]: series, index=dates, values=cpi change values as float (e.g. 0.015 for 1.5%)
#     """
#     # Convert to pd.DatetimeIndex
#     dates = pd.DatetimeIndex(dates)

#     # Check all dates are the first of the month
#     if not (dates.day == 1).all():
#         wrong_dates = dates[dates.day != 1]
#         raise KeyError(f"dates must the first of the month. Got {wrong_dates}.")

#     # Read existing CPI in cache
#     existing_cpi_df = pd.read_csv(__CPI_CACHE__, header=0, index_col=0)
#     existing_cpi_df.index = pd.to_datetime(existing_cpi_df.index, format="%Y-%m-%d")  # from str to pd.Timestamp

#     # If exists in cache - return data
#     if pd.Index(dates).isin(existing_cpi_df.index).all():
#         return existing_cpi_df.loc[dates, "CPI"]  # pd.Series

#     # If not in cache and the max queried date is below the max date in cache - there's an unknown problem.
#     if max(dates) <= max(existing_cpi_df.index):
#         raise KeyError(
#             f"Unknown problem in querying CPI. Dates are not found. Max: {max(dates)}"
#             f" Max in cache: {max(existing_cpi_df.index)}"
#         )

#     # If not in cache, try to fetch from CBS
#     start_date = min(dates) - relativedelta(months=1)  # checking differences between months
#     end_date = max(dates)
#     url = (
#         "https://api.cbs.gov.il/index/data/price"
#         "?id=120010"
#         "&format=json"
#         "&download=false"
#         f"&startPeriod={start_date:%m-%Y}"
#         f"&endPeriod={end_date:%m-%Y}"
#         "&lang=en"
#         "&coef=True"
#     )

#     response = requests.get(url)

#     # Get difference between months
#     data = response.json()["month"][0]["date"]
#     data = {pd.Timestamp(i["year"], i["month"], 1): i for i in data}
#     _dates = pd.date_range(start_date, end_date, freq="MS")
#     cpi_changes = pd.Series(index=_dates[1:], dtype=float)
#     for former_date, date in zip(_dates[:-1], _dates[1:]):
#         curr_base = data[date]["currBase"]
#         former_base = data[former_date]["currBase"]
#         curr_value = curr_base["value"]

#         # Handle different bases
#         if curr_base["baseDesc"] != former_base["baseDesc"]:
#             prev_bases = data[date]["prevBase"]
#             for base in prev_bases:
#                 curr_value *= base["coeff"]
#                 if base["baseDesc"] == former_base["baseDesc"]:
#                     break

#         curr_change = curr_value / former_base["value"] - 1
#         orig_change = data[date]["percent"] / 100
#         diff = curr_change - orig_change
#         if np.abs(diff) >= 0.0005:
#             raise ValueError(f"Mismatch calculating new CPI changes:: {curr_change=:,.2f} {orig_change=} {diff=}")
#         cpi_changes[date] = curr_change
#     new_cpi_data = cpi_changes.to_frame("CPI")

#     if not pd.Index(dates).isin(new_cpi_data.index).all():
#         missing_dates = pd.Index(dates)[~pd.Index(dates).isin(new_cpi_data.index)].to_list()
#         raise KeyError(f"Missing CPI for dates {missing_dates}")

#     # Write new data to cache
#     full_cpi = existing_cpi_df.combine_first(new_cpi_data)
#     full_cpi.index = full_cpi.index.strftime("%Y-%m-%d")  # from pd.Timestamp to str
#     full_cpi.to_csv(__CPI_CACHE__, header=True, index=True)

#     # Return as series only with wanted dates
#     return new_cpi_data.loc[dates, "CPI"]