
import datetime as dt
from typing import Iterable, Union, Literal

from pycountry import countries
import pandas as pd
import CSCORE.Data.API.fetchers as ftch
import CSCORE.Data.API.posters as posters

########################################################################
# Global Variables
########################################################################

# # Paths
# __FX_CACHE__ = 'FxRatesCache'
# __TAX_CACHE__ = '../__utils__/tabular_data/countrytaxrates.xls'
# __TRP_CACHE__ = '../__utils__/tabular_data/damodaran_trp.xlsx'
# __GDP_CACHE__ = '../__utils__/tabular_data/real_gdp_by_area.xlsx'
# __BOI_FX_CACHE__ = '../__utils__/tabular_data/boi_fx_rates.csv'
# __GDP_CACHE_PRE_COVID__ = '../__utils__/tabular_data/real_gdp_by_area_pre_COVID.xlsx'

# # Constants
# Source = Literal["factset", "boi"]  # Add ": TypeAlias" in python v3.10
# __FX_DENOMS__ = set(
#     'USD ILS AUD GBP JPY CNY CAD CHF SGD EUR SEK DKK HKD INR THB MMK VND MXN RUB PLN RON TWD BGN'.split()  # all compared to USD
# )
# __BOI_DENOMS__ = set(
#     [
#         "SEK",
#         "JPY",
#         "USD",
#         "EUR",
#         "LBP",
#         "NOK",
#         "AUD",
#         "GBP",
#         "EGP",
#         "CHF",
#         "DKK",
#         "CAD",
#         "JOD",
#         "ZAR",
#         "ILS",
#     ]
# )

# ##########################################################################
# # Functions
# ###########################################################################

# def read_fx_table(source: Source) -> pd.DataFrame:
#     """Read fx table from disk cache.
#     Cache it on memory for runtime performance.

#     Args:
#         source (Source): source of fx rates, either "factset" or "boi"

#     Raises:
#         ValueError: Unknown source.

#     Returns:
#         pd.DataFrame: FX table.
#     """
#     if source == "factset":
#         # Changes since last read
#         FX_table = ftch.get_table_from_CSDB(f"{__FX_CACHE__}_FX")
#         return FX_table
    
#     elif source == "boi":
#         BOI_table = pd.read_csv(__BOI_FX_CACHE__, index_col="date", parse_dates=["date"])
#         # If there is no data for the last 5 days, try to update the cache
#         if (
#             BOI_table.index.max() < pd.Timestamp.now() - pd.Timedelta(days=5)
#             and posters.update_fx_rates_boi(BOI_table) 
#         ):
#             BOI_table = pd.read_csv(__BOI_FX_CACHE__, index_col="date", parse_dates=["date"])


#         return BOI_table

#     raise ValueError(f"Unknown source: {source}")


# def get_forex_rates(
#     dates: Iterable[pd.Timestamp],
#     denominations: Iterable[str],
#     source: Source = "factset",
#     source_fallback: bool = True,
# ):
#     """Get forex change rates for given denomination in given gates, using static excel file database.
#     In case there is no information in a given date, information for previous day(s) is retrieved, up to 10 days.

#     Args:
#         dates (iterable[dt.date|dt.datetime]): iterable of date to get forex in
#         denominations (iterable[str]): iterable of denominations, format "EUR/USD"
#         source (Source, optional): source of data - "factset" or "boi". Defaults to "factset".
#         source_fallback (bool, optional): If True, try to get data from the other source if the first fails. Defaults to True.

#     Raises:
#         ValueError: Unknown source.
#         ParserError: Pandas could not parse some given date.
#         KeyError: There is no (future) data for some given date in cache yet. Try updating the database file.
#         RuntimeError: Unexpected error. Report bug.
#         KeyError: Could not get data after multiple trials for previous days.

#     Returns:
#         pd.DataFrame: dataframe of forex with dates as index, denominations as columns.
#     """
#     # Validate source
#     if not source in ("factset", "boi"):
#         raise ValueError(f"Unknown source: {source}. Supported sources are 'factset' and 'boi'.")

#     # Convert all dates to pd.Timestamps
#     dates = pd.to_datetime(dates, errors="raise")  # raises ParserError if cannot parse

#     # Check all denoms are supported
#     legal_vals = __FX_DENOMS__ if source == "factset" else __BOI_DENOMS__
#     other_legal_vals = __BOI_DENOMS__ if source == "factset" else __FX_DENOMS__
#     illegal_denoms = set()
#     need_other_source = False
#     for denom in denominations:
#         from_, to_ = denom.split("/")
#         if from_ in legal_vals and to_ in legal_vals:
#             pass  # Currencies are supported
#         elif source_fallback and from_ in other_legal_vals and to_ in other_legal_vals:
#             # Currencies are supported in the other source
#             need_other_source = True
#         else:
#             illegal_denoms.add(denom)
#     if illegal_denoms:
#         raise ValueError(f"Unsupported currencies: {illegal_denoms}")

#     out_fx_table = pd.DataFrame(index=dates, columns=denominations, dtype=float)

#     # Fill in obvious cases
#     for denom in denominations:
#         from_, to_ = denom.split("/")
#         if from_ == to_:
#             out_fx_table.loc[dates, denom] = 1.0

#     # If all already filled, return
#     if not out_fx_table.isna().any().any():
#         # change index to dt.date for backwards compatibility
#         out_fx_table = out_fx_table.set_index(out_fx_table.index.date)
#         return out_fx_table

#     # Read cache data
#     fx_table = read_fx_table(source)
#     if need_other_source:
#         other_fx_table = read_fx_table("boi" if source == "factset" else "factset")

#     # Check that there is no request for future date
#     if fx_table.index.max() < max(dates):
#         raise KeyError(f"There is no data for {max(dates)} yet. Max in cache: {fx_table.index.max()}.")
#     if need_other_source and other_fx_table.index.max() < max(dates):
#         raise KeyError(f"There is no data for {max(dates)} yet. Max in cache: {other_fx_table.index.max()}.")

#     for denom in denominations:
#         # Get denomination conversion rates, based on XXX/USD or XXX/ILS known values.
#         from_, to_ = denom.split("/")

#         # if from_ == to_, already filled with 1.
#         if from_ == to_:
#             continue

#         # Get rates from cache
#         if from_ in legal_vals and to_ in legal_vals:
#             denom_rates = (fx_table[from_] / fx_table[to_]).dropna()
#         elif source_fallback and from_ in other_legal_vals and to_ in other_legal_vals:
#             denom_rates = (other_fx_table[from_] / other_fx_table[to_]).dropna()
#         else:
#             raise RuntimeError(f"Unexpected error. {from_=}, {to_=}, {source=}, {source_fallback=}")

#         # Query for needed dates.
#         for date in dates:
#             # Find exact date or closest previous date
#             best_existing_date = denom_rates.index[denom_rates.index.get_indexer([date], method="ffill")[0]]
#             if (date - best_existing_date).days >= 10:
#                 raise KeyError(f"There is no data for {date} or the previous 9 days, denom:{denom}.")
#             assert not (date - best_existing_date).days < 0

#             out_fx_table.at[date, denom] = denom_rates[best_existing_date]

#     # change index to dt.date for backwards compatibility
#     out_fx_table = out_fx_table.set_index(out_fx_table.index.date)
#     return out_fx_table


# def get_forex_rates_periods(
#     periods: Iterable[pd.Period],
#     denominations: Iterable[str],
#     source: Source = "factset",
#     source_fallback: bool = True,
# ) -> pd.DataFrame:
#     """Get forex change rates for given denomination in given periods, using static excel file database.
#     output as pd.DataFrame with:
#         columns: given denominations (order not preserved).
#         index: Multi-Index of (periods X ["last_end", "start", "avg", "end"])
#             "last_end = (period - 1).end_time (for completeness, note hours, minutes, seconds zeroed)
#             "start" = period.start_time
#             "avg" = [period.start_time: period.end_time].mean()
#             "end" = period.end_time (but with hours, minutes, seconds zeroed)

#     Args:
#         periods (Iterable[pd.Period]): iterable of periods to get forex in.
#         denominations (Iterable[str]): iterable of denominations, format "EUR/USD".
#         source (str, optional): source of data - "factset" or "boi". Defaults to "factset".
#         source_fallback (bool, optional): If True, try to get data from the other source if the first fails. Defaults to True.

#     Raises:
#         ValueError: Unknown source.
#         KeyError: Given currency not supported.
#         KeyError: There is no (future) data for some given date in cache yet. Try updating the database file.
#         KeyError: There is no (past) data for some given date in cache.
#         RuntimeError: Unexpected error. Report bug.

#     Returns:
#         pd.DataFrame: described above.
#     """
#     # Validate source
#     if not source in ("factset", "boi"):
#         raise ValueError(f"Unknown source: {source}. Supported sources are 'factset' and 'boi'.")
#     denominations = list(set(denominations))

#     # Check all denoms are supported
#     legal_vals = __FX_DENOMS__ if source == "factset" else __BOI_DENOMS__
#     other_legal_vals = __BOI_DENOMS__ if source == "factset" else __FX_DENOMS__
#     illegal_denoms = set()
#     need_other_source = False
#     for denom in denominations:
#         from_, to_ = denom.split("/")
#         if from_ in legal_vals and to_ in legal_vals:
#             pass  # Currencies are supported
#         elif source_fallback and from_ in other_legal_vals and to_ in other_legal_vals:
#             # Currencies are supported in the other source
#             need_other_source = True
#         else:
#             illegal_denoms.add(denom)
#     if illegal_denoms:
#         raise ValueError(f"Unsupported currencies: {illegal_denoms}")

#     index = pd.MultiIndex.from_product((periods, ["last_end", "start", "avg", "end"]))
#     out_fx_table = pd.DataFrame(index=index, columns=denominations, dtype=float)

#     # Fill in obvious cases
#     for denom in denominations:
#         from_, to_ = denom.split("/")
#         if from_ == to_:
#             out_fx_table.loc[:, denom] = 1.0

#     # If all already filled, return
#     if not out_fx_table.isna().any().any():
#         return out_fx_table

#     # Read cache data
#     fx_table = read_fx_table(source)
#     existing_min_date, existing_max_date = fx_table.index.min(), fx_table.index.max()
#     if need_other_source:
#         other_fx_table = read_fx_table("boi" if source == "factset" else "factset")
#         existing_min_date = max(other_fx_table.index.min(), existing_min_date)
#         existing_max_date = min(other_fx_table.index.max(), existing_max_date)
#     min_date = min(periods).start_time
#     max_date = max(periods).end_time.floor("D")

#     # Check that there is no request for future date
#     if existing_max_date < max_date:
#         raise KeyError(f"There is no data for {max_date} yet. Max in cache: {existing_max_date}.")
#     if existing_min_date > min_date:
#         raise KeyError(f"There is no data for {min_date}. Min in cache: {existing_min_date}.")
#     fx_table = fx_table.loc[min_date - pd.Timedelta(days=9):max_date]
#     if need_other_source:
#         other_fx_table = other_fx_table.loc[min_date - pd.Timedelta(days=9):max_date]

#     for denom in denominations:
#         # Get denomination conversion rates, based on XXX/USD known values.
#         from_, to_ = denom.split("/")

#         # if from_ == to_, already filled with 1.
#         if from_ == to_:
#             continue

#         if from_ in legal_vals and to_ in legal_vals:
#             take_table = fx_table
#         elif source_fallback and from_ in other_legal_vals and to_ in other_legal_vals:
#             take_table = other_fx_table
#         else:
#             raise RuntimeError(f"Unexpected error. {from_=}, {to_=}, {source=}, {source_fallback=}")

#         denom_rates = take_table[from_] / take_table[to_]
#         fx_index = take_table.index

#         # Query for needed dates.
#         for period in periods:
#             # Effective last_end, start, and end dates, take last existing
#             eff_last_end = fx_index[fx_index.get_indexer([(period - 1).end_time], method="ffill")[0]]
#             eff_start = fx_index[fx_index.get_indexer([period.start_time], method="ffill")[0]]
#             eff_end = fx_index[fx_index.get_indexer([period.end_time], method="ffill")[0]]

#             # Find exact date or closest previous date
#             out_fx_table.at[(period, "last_end"), denom] = denom_rates[eff_last_end]
#             out_fx_table.at[(period, "start"), denom] = denom_rates[eff_start]
#             out_fx_table.at[(period, "avg"), denom] = denom_rates[period.start_time : period.end_time].mean()
#             out_fx_table.at[(period, "end"), denom] = denom_rates[eff_end]

#     return out_fx_table

# def get_country_tax(year, alpha_2=None, alpha_3=None, name=None):
#     """Get the tax rate of a given country and year. Country is given in exactly one way - alpha_2, alpha_3 or name.

#     Args:
#         year (int): year of tax query.
#         alpha_2 (str, optional): 2-digits ISO code. Defaults to None.
#         alpha_3 (str, optional): 3-digits ISO code. Defaults to None.
#         name (str, optional): exact name of the country. Defaults to None.

#     Raises:
#         ValueError: illegal country name or code.

#     Returns:
#         float: tax rate.
#     """
#     assert year >= 2014 and year <= 2023, f'year must be between 2014 to 2023. Got "{year}"'
#     year -= 1
#     assert (alpha_2 is not None) + (alpha_3 is not None) + (
#         name is not None
#     ) == 1, 'Exactly one of "alpha_2", "alpha_3", "name" needs to be provided.'

#     specials = {
#         "Taiwan, Province of China": "Taiwan",
#         "Russian Federation": "Russia",
#     }

#     if name:
#         specials_ = {v: k for k, v in specials.items()}  # reverse dictionary
#         name = specials_.get(name.capitalize(), name)  # stays the same if not a special case
#     if alpha_2:
#         ct = countries.get(alpha_2=alpha_2)
#     elif alpha_3:
#         ct = countries.get(alpha_3=alpha_3)
#     else:
#         ct = countries.get(name=name)

#     if ct is None:
#         raise ValueError(f"Country not found: {alpha_2 if alpha_2 else alpha_3 if alpha_3 else name}")
#     else:
#         name = ct.name

#     name = specials.get(name, name)  # if not a special case - stays the same

#     df = pd.read_excel(__TAX_CACHE__, index_col=0)
#     return df.at[name, str(year)]


# def get_total_risk_premium(date: Union[pd.Timestamp, dt.date, dt.datetime]):
#     """Return total risk premium series from Damodaran database.
#     The date taken is the last update available given the input `date`.
#     The series is made of `Region`->`Total Risk Premium` pairs.

#     Args:
#         date (Union[pd.Timestamp, dt.date, dt.datetime]): date to query - or before if does not exist.

#     Returns:
#         pd.Series: `Region->TRP` mapping.
#     """
#     date = pd.Timestamp(date)
#     df = pd.read_excel(__TRP_CACHE__, index_col=0, engine="openpyxl")
#     df = df.set_index("Take from")  # index should be "Take from" column

#     # Get last time the database was updated prior to given date
#     try:
#         last_known_trp = df.iloc[df.index.get_indexer([date], method="ffill")[0]]
#     except KeyError as ke:
#         raise KeyError(f"Total risk premium has no data for {date}.")

#     return last_known_trp


# def get_areas_gdp(value_type: str, pre_covid=False) -> pd.DataFrame:
#     """return the aggregated GDP levels or cumulative growth, for previous years
#     and estimation for future years.

#     Args:
#         value_type (str): type of values wanted -
#             "levels" - absolute values of GDP.
#             "changes" - cumulative change since first year in cache.
#         pre_covid (bool): use predictions made pre COVID pandemic. Defaults to False.

#     Raises:
#         ValueError: illegal `value_type`

#     Returns:
#         pd.DataFrame: GDP values by areas and years
#     """
#     if value_type not in ["levels", "changes"]:
#         raise ValueError(f'Got illegal value_type ({value_type}). Expected "levels" or "changes".')

#     fp = __GDP_CACHE_PRE_COVID__ if pre_covid else __GDP_CACHE__
#     gdp = pd.read_excel(fp, "all_" + value_type, index_col=0, engine="openpyxl")
#     return gdp