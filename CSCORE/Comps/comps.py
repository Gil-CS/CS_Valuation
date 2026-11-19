#######################################################################
# Imports
#######################################################################

import time
import pandas as pd
import numpy as np
from typing import List, Dict, Literal, Optional, Union
import warnings
import datetime
from io import BytesIO
import yfinance as yf

# Filter out scipy kurtosis test warnings
warnings.filterwarnings("ignore", category=UserWarning, module="scipy.stats._axis_nan_policy")

import os
import io
import openpyxl

from CSCORE.Charts import charts as chrt
from CSCORE.Estimations import beta_vol as bv
from CSCORE.Data.API import fetchers as fetchers
from CSCORE.Outputs import excel as csxl


##############################################################################
# Constants
##############################################################################

COUNTRIES_MAP = fetchers.get_tax_rates_from_CSDB()[["country", "code"]].drop_duplicates()

INDEXES = pd.DataFrame(
    {
        "Exchange": ["NasdaqGS", "NYSE", "S&P"],
        "Name": ["NASDAQ Composite", "NYSE Composite", "SP 500"],
        "Ticker": ["^NDX", "^NYA", "^GSPC"],
    }
)

#######################################################################
# Class - HistoricalStatistic
#######################################################################


class HistoricalStatistic:

    def __init__(
        self,
        statistic: Literal["vol", "beta"] = "vol",
        valuation_date: pd.Timestamp = pd.NaT,
        company: str = None,
        symbol: str = None,
        currency: str = "USD",
        leverage: float = 0,
        tax_rate: float = 0,
        pps_series: pd.Series = None,
        market_series: pd.Series = None,
        dates_series: pd.Series = None,
        prices_df: pd.DataFrame = None,
        drop_until_convergence: bool = False,
        return_n_outliers: bool = False,
        cached_statistics: pd.DataFrame = None,
    ):
        """
        Initialize a HistoricalStatistic object.

        Args:
            statistic (Literal[&quot;vol&quot;, &quot;beta&quot;], optional): The statistic to calculate. Defaults to "vol".
            valuation_date (pd.Timestamp, optional): The date of the valuation. Defaults to pd.NaT.
            company (str, optional): The name of the company. Defaults to None.
            symbol (str, optional): The symbol of the company. Defaults to None.
            currency (str, optional): The currency of the company. Defaults to "USD".
            leverage (float, optional): The leverage of the company. Defaults to 0.
            tax_rate (float, optional): The tax rate of the company. Defaults to 0.
            pps_series (pd.Series, optional): The price series of the company. Defaults to None.
            market_series (pd.Series, optional): The market series of the company. Defaults to None.
            dates_series (pd.Series, optional): The dates series of the company. Defaults to None.
            prices_df (pd.DataFrame, optional): The prices dataframe of the company. Defaults to None.
            drop_until_convergence (bool, optional): Whether to drop until convergence. Defaults to False.
            return_n_outliers (bool, optional): Whether to return the number of outliers. Defaults to False.
        """
        ####################
        # Valuation Data
        ####################

        # Attributes
        self.Statistic = statistic
        self.Valuation_date = valuation_date
        self.Company = company
        self.Symbol = symbol
        self.Currency = currency
        self.Leverage = leverage
        self.Tax_rate = tax_rate
        self.Drop_until_convergence = drop_until_convergence
        self.Return_n_outliers = return_n_outliers

        ####################
        # Stock Price History
        ####################

        # Get the prices dataframe
        self.Prices_df = (
            prices_df
            if isinstance(prices_df, pd.DataFrame)
            else (
                bv.get_comps_prices_data_indexed_by_date(
                    dates_series=dates_series,
                    pps_series=pps_series,
                    market_series=market_series,
                )
                if (isinstance(dates_series, pd.Series) and isinstance(pps_series, pd.Series))
                else None
            )
        )

        # Get the S0
        self.S0 = None
        if isinstance(self.Prices_df, pd.DataFrame) and not self.Prices_df.empty:
            try:
                self.S0 = self.Prices_df.loc[
                    self.Prices_df.index.get_indexer([valuation_date], method="nearest")[0], "Price"
                ]
            except (IndexError, KeyError):
                self.S0 = None

        # Get the historical statistic
        self.Stat_df = cached_statistics
        if self.Stat_df is None and isinstance(self.Prices_df, pd.DataFrame):
            self.Stat_df = self.get_historical_stat()

    ########################## Methods #########################################

    ########### __repr__ ###########

    def __repr__(self):
        return f"HistoricalStatistic(statistic={self.Statistic}, valuation_date={self.Valuation_date}, company={self.Company})"

    ########### time_series ###########

    def time_series(
        self,
        height: float = 5,
        fill_with_color: bool = True,
        z=None,
        return_fig: bool = False,
    ):
        """
        Plot the time series of the prices.

        Args:
            height (float, optional): The height of the plot. Defaults to 5.
            fill_with_color (bool, optional): Whether to fill the plot with color. Defaults to True.
            z (_type_, optional): _description_. Defaults to None.
            return_fig (bool, optional): Whether to return the figure. Defaults to False.
        """
        return chrt.time_series_plot(
            self.Prices_df,
            height=height,
            fill_with_color=fill_with_color,
            z=z,
            currency=self.Currency,
            return_fig=return_fig,
        )

    ########### plot_historical_price ###########

    def plot_historical_price(
        self,
        height: float = 5,
        frequency: str = "Daily",
        return_fig: bool = False,
    ):
        """
        Plot the historical price.

        Args:
            height (float, optional): The height of the plot. Defaults to 5.
            frequency (str, optional): The frequency of the plot. Defaults to "Daily".
            return_fig (bool, optional): Whether to return the figure. Defaults to False.
        """
        return chrt.historical_vol_plot(
            self.Prices_df,
            height=height,
            frequency=frequency,
            return_fig=return_fig,
        )

    ########### get_historical_stat ###########

    def get_historical_stat(self):
        """
        Get the historical statistic.

        Returns:
            pd.DataFrame: The historical statistic.
        """
        outliers = [3, 2.5, 2, 1.5, 0]
        if not isinstance(self.Prices_df, pd.DataFrame) or self.Prices_df.empty:
            return pd.DataFrame()

        # Check if we have enough data points for statistical validity
        min_required_points = 20
        if len(self.Prices_df) < min_required_points:
            warnings.warn(
                f"Sample size ({len(self.Prices_df)}) is less than the recommended minimum ({min_required_points}) for statistical validity. Results may not be reliable."
            )

        period_list = [
            f"{period} Years"
            for period in range(1, int(np.round(self.Prices_df.index.max().year - self.Prices_df.index.min().year + 1)))
        ]

        stat_df = pd.DataFrame(
            columns=[
                "No Outliers",
                "3 Std Dev Outliers",
                "2.5 Std Dev Outliers",
                "2 Std Dev Outliers",
                "1.5 Std Dev Outliers",
            ],
            index=pd.MultiIndex.from_product(
                [
                    period_list,
                    ["Daily", "Weekly", "Monthly"],
                ]
            ),
        ).rename_axis(index=["Period", "Frequency"])

        weekly_prices_df = bv.get_frequency_data(
            self.Prices_df, "Weekly", include_market="Market" in self.Prices_df.columns
        )
        monthly_prices_df = bv.get_frequency_data(
            self.Prices_df, "Monthly", include_market="Market" in self.Prices_df.columns
        )
        frequencies_dfs = [self.Prices_df, weekly_prices_df, monthly_prices_df]

        for outlier, outlier_col in zip(outliers, stat_df.columns):
            if self.Statistic == "vol":
                for frequency, prices_df in zip(["Daily", "Weekly", "Monthly"], frequencies_dfs):
                    for period in period_list:
                        # Skip calculation if we don't have enough data points
                        if len(prices_df) < min_required_points:
                            stat_df.loc[(period, frequency), outlier_col] = np.nan
                            continue

                        vol = bv.get_historical_vol(
                            price_df=prices_df,
                            frequency=frequency,
                            period=float(period.split(" ")[0]),
                            remove_outliers=(outlier != 0),
                            n_std=outlier if outlier != 0 else None,
                            drop_until_convergence=self.Drop_until_convergence,
                            return_n_outliers=False,
                            return_std_before_outliers_removal=False,
                        )

                        # Use proper pandas indexing to avoid chained assignment
                        stat_df.loc[(period, frequency), outlier_col] = vol

            elif self.Statistic == "beta":
                for frequency, prices_df in zip(["Daily", "Weekly", "Monthly"], frequencies_dfs):
                    for period in period_list:
                        # Skip calculation if we don't have enough data points
                        if len(prices_df) < min_required_points:
                            stat_df.loc[(period, frequency), outlier_col] = np.nan
                            continue

                        beta = bv.get_historical_beta(
                            price_df=prices_df,
                            frequency=frequency,
                            period=float(period.split(" ")[0]),
                            remove_outliers=(outlier != 0),
                            n_beta=outlier if outlier != 0 else None,
                            drop_until_convergence=self.Drop_until_convergence,
                            return_n_outliers=False,
                            return_beta_before_outliers_removal=False,
                            return_summary=False,
                        )
                        # Use proper pandas indexing to avoid chained assignment
                        stat_df.loc[(period, frequency), outlier_col] = beta

        return stat_df

    ########### present_stat ###########

    def present_stat(self):
        """
        Present the historical statistic.

        Returns:
            pd.DataFrame: The historical statistic.
        """
        return self.Stat_df.style.format("{:.2%}") if self.Statistic == "vol" else self.Stat_df.style.format("{:.2f}")

    def plot_stat_df(
        self,
        return_buffer: bool = False,
        height: int = 800,
        width: int = 1200,
        show_fig: bool = True,
        outliers_removal: str = "3 Std Dev Outliers",
        return_fig: bool = True,
    ):
        """
        Plot the historical statistic.

        Args:
            return_buffer (bool, optional): Whether to return the buffer. Defaults to False.
            height (int, optional): The height of the plot. Defaults to 800.
            width (int, optional): The width of the plot. Defaults to 1200.
            show_fig (bool, optional): Whether to show the figure. Defaults to True.
            outliers_removal (str, optional): The outliers removal. Defaults to "3 Std Dev Outliers".
            return_fig (bool, optional): Whether to return the figure. Defaults to True.
        """
        return chrt.plot_stat_df(
            stat_df=self.Stat_df,
            prices_df=self.Prices_df,
            statistic=self.Statistic,
            outliers_removal=outliers_removal,
            leverage=self.Leverage,
            tax_rate=self.Tax_rate,
            return_buffer=return_buffer,
            height=height,
            width=width,
            show_fig=show_fig,
            return_fig=return_fig,
        )


#######################################################################
# class - Company
#######################################################################


class Company:
    def __init__(
        self,
        name: str = None,
        symbol: str = None,
        analysis_date: pd.Timestamp = pd.NaT,
        industry: str = None,
        website: str = None,
        description: str = None,
        exchange: str = None,
        country: str = None,
        currency: str = None,
        leverage: float = None,
        tax_rate: float = None,
        company_ws: openpyxl.worksheet.worksheet.Worksheet = None,
        balance_sheet: pd.DataFrame = None,
        income_statement: pd.DataFrame = None,
        prices_df: pd.DataFrame = None,
        cached_statistics: dict = None,
    ):
        """
        Initialize a Company object.

        Args:
            name (str, optional): The name of the company. Defaults to None.
            symbol (str, optional): The symbol of the company. Defaults to None.
            analysis_date (pd.Timestamp, optional): The date of the analysis. Defaults to pd.NaT.
            industry (str, optional): The industry of the company. Defaults to None.
            website (str, optional): The website of the company. Defaults to None.
            description (str, optional): The description of the company. Defaults to None.
            exchange (str, optional): The exchange of the company. Defaults to None.
            country (str, optional): The country of the company. Defaults to None.
            currency (str, optional): The currency of the company. Defaults to None.
            leverage (float, optional): The leverage of the company. Defaults to None.
            tax_rate (float, optional): The tax rate of the company. Defaults to None.
            company_ws (openpyxl.worksheet.worksheet.Worksheet, optional): The worksheet of the company. Defaults to None.
            balance_sheet (pd.DataFrame, optional): The balance sheet of the company. Defaults to None.
            income_statement (pd.DataFrame, optional): The income statement of the company. Defaults to None.
            prices_df (pd.DataFrame, optional): The prices dataframe of the company. Defaults to None.
        """

        # Attributes
        self.Analysis_date = analysis_date
        self.Leverage = leverage
        self.Country = country
        self.Tax_rate = tax_rate

        # Get the attributes from the excel sheet
        if company_ws is not None:
            (
                self.Name,
                self.Symbol,
                self.Industry,
                self.Website,
                self.Exchange,
                self.Currency,
                self.Description,
                self.Balance_sheet,
                self.Income_statement,
            ) = self.get_attributes_from_excel_sheet(company_ws)

        # Get the attributes from the input
        else:
            self.Name = name
            self.Symbol = symbol
            self.Industry = industry
            self.Website = website
            self.Description = description
            self.Exchange = exchange
            self.Currency = currency
            self.Balance_sheet = balance_sheet
            self.Income_statement = income_statement

        # Get the prices dataframe
        self.Prices_df = prices_df

        # Get the historical volatility
        self.Historical_volatility: HistoricalStatistic = (
            None
            if not isinstance(prices_df, pd.DataFrame)
            else HistoricalStatistic(
                statistic="vol",
                leverage=self.Leverage,
                tax_rate=self.Tax_rate,
                valuation_date=self.Analysis_date,
                company=self.Name,
                symbol=self.Symbol,
                prices_df=self.Prices_df,
                cached_statistics=(cached_statistics or {}).get("vol"),
            )
        )

        # Get the historical beta
        self.Historical_beta: HistoricalStatistic = (
            None
            if not isinstance(prices_df, pd.DataFrame)
            else HistoricalStatistic(
                statistic="beta",
                leverage=self.Leverage,
                tax_rate=self.Tax_rate,
                valuation_date=self.Analysis_date,
                company=self.Name,
                symbol=self.Symbol,
                prices_df=self.Prices_df,
                cached_statistics=(cached_statistics or {}).get("beta"),
            )
        )

    ###################################### Methods ######################################

    ########### __repr__ ###########

    def __repr__(self):
        return f"Company(name={self.Name}, symbol={self.Symbol}, analysis_date={self.Analysis_date})"

    ########### get_attributes_from_excel_sheet ###########

    @staticmethod
    def get_attributes_from_excel_sheet(
        ws: Optional[openpyxl.worksheet.worksheet.Worksheet] = None,
        ws_df: Optional[pd.DataFrame] = None,
        sheet_name: Optional[str] = None,
    ):
        """
        Get the attributes from the excel sheet.

        Args:
            ws (openpyxl.worksheet.worksheet.Worksheet, optional): The worksheet of the company. Defaults to None.
            ws_df (pd.DataFrame, optional): The dataframe of the worksheet. Defaults to None.
            sheet_name (str, optional): The name of the sheet. Defaults to None.
        """

        # First, if the worksheet is provided, get the dataframe from the worksheet and get the symbol from the ws.title
        if isinstance(ws, openpyxl.worksheet.worksheet.Worksheet):
            ws_df = pd.DataFrame(ws.values)
            symbol = ws.title if not sheet_name else sheet_name
            ws_df = ws_df.iloc[4:]

        # If the dataframe is provided, get the symbol from the sheet name
        elif isinstance(ws_df, pd.DataFrame):
            symbol = sheet_name

        # If neither is provided, raise an error
        else:
            raise ValueError("Both ws and ws_df are None")

        # Set the columns, and drop the first row
        ws_df.columns = ws_df.iloc[0]
        ws_df = ws_df.iloc[1:]

        # Get the attributes
        atrributes = ws_df.iloc[0:, 2:4].dropna(how="all").set_index("Name")

        # Get the description
        description = ws_df.columns[5]

        # Get the income statement
        income_statement = ws_df.iloc[0:, 14:20].dropna(how="all")
        income_statement = income_statement.set_index(income_statement.columns[0]).rename_axis(
            "Income Statement", axis=0
        )
        if datetime.time(0, 0) in income_statement.columns:
            income_statement.drop(columns=[datetime.time(0, 0)], inplace=True)
        new_cols_IS = [col for col in income_statement.columns if pd.notna(col) and col]
        income_statement = income_statement[new_cols_IS]

        # Get the balance sheet
        balance_sheet = ws_df.iloc[0:, 23:29].dropna(how="all")
        balance_sheet.columns = ["Balance Sheet"] + balance_sheet.columns[1:].tolist()
        balance_sheet = balance_sheet.set_index("Balance Sheet")
        if datetime.time(0, 0) in balance_sheet.columns:
            balance_sheet.drop(columns=[datetime.time(0, 0)], inplace=True)
        new_cols_BS = [col for col in balance_sheet.columns if pd.notna(col) and col]
        balance_sheet = balance_sheet[new_cols_BS]

        # Get the name, industry, website, exchange, country, currency from the attributes
        name = atrributes.columns[0]
        industry = atrributes.loc["Industry", name]
        website = atrributes.loc["Web Site", name]
        exchange = atrributes.loc["Exchange", name]
        currency = atrributes.loc["Trading currency", name]

        # Return the attributes, description, balance sheet, income statement
        return name, symbol, industry, website, exchange, currency, description, balance_sheet, income_statement

    ########### get_historical_volatility ###########

    def get_historical_volatility(self, drop_until_convergence: bool = False, return_n_outliers: bool = False):
        """
        Get the historical volatility.

        Args:
            drop_until_convergence (bool, optional): Whether to drop until convergence. Defaults to False.
            return_n_outliers (bool, optional): Whether to return the number of outliers. Defaults to False.
        """
        self.Historical_volatility = HistoricalStatistic(
            statistic="vol",
            valuation_date=self.Analysis_date,
            company=self.Name,
            symbol=self.Symbol,
            pps_series=self.Prices_df["Price"],
            market_series=self.Prices_df["Market"],
            dates_series=self.Prices_df.index,
            drop_until_convergence=drop_until_convergence,
            return_n_outliers=return_n_outliers,
            tax_rate=self.Tax_rate,
        )
        return self.Historical_volatility

    ########### get_historical_beta ###########

    def get_historical_beta(self, drop_until_convergence: bool = False, return_n_outliers: bool = False):
        """
        Get the historical beta.
        """
        self.Historical_beta = HistoricalStatistic(
            statistic="beta",
            valuation_date=self.Analysis_date,
            company=self.Name,
            symbol=self.Symbol,
            pps_series=self.Prices_df["Price"],
            market_series=self.Prices_df["Market"],
            dates_series=self.Prices_df.index,
            drop_until_convergence=drop_until_convergence,
            return_n_outliers=return_n_outliers,
            tax_rate=self.Tax_rate,
        )
        return self.Historical_beta


#######################################################################
# class - CompsStatistic
#######################################################################


class CompsStatistic:

    def __init__(
        self,
        statistic: Literal["vol", "beta"] = "vol",
        analysis_date: pd.Timestamp = pd.NaT,
        comps_list: List[Company] = [],
        meta_df: pd.DataFrame = None,
        main_company: Company = None,
        frequency: Literal["Daily", "Weekly", "Monthly"] = "Daily",
        period: Literal["1 Years", "2 Years", "3 Years", "4 Years", "5 Years"] = "5 Years",
        outliers: Literal[
            "3 Std Dev Outliers", "2.5 Std Dev Outliers", "2 Std Dev Outliers", "1.5 Std Dev Outliers", "No Outliers"
        ] = "3 Std Dev Outliers",
        drop_outliers_until_convergence: bool = False,
        unlevered: bool = True,
    ):
        """
        Initialize a CompsStatistic object.

        Args:
            statistic (Literal[&quot;vol&quot;, &quot;beta&quot;], optional): The statistic to calculate. Defaults to "vol".
            analysis_date (pd.Timestamp, optional): The date of the analysis. Defaults to pd.NaT.
            comps_list (List[Company], optional): The list of comps. Defaults to [].
            meta_df (pd.DataFrame, optional): The metadata dataframe. Defaults to None.
            main_company (Company, optional): The main company. Defaults to None.
            frequency (Literal[Daily, Weekly, Monthly], optional): The frequency of the data. Defaults to "Daily".
            period (Literal[1 Years, 2 Years, 3 Years, 4 Years, 5 Years], optional): The period of the data. Defaults to "5 Years".
            outliers (Literal[3 Std Dev Outliers, 2.5 Std Dev Outliers, 2 Std Dev Outliers, 1.5 Std Dev Outliers, No Outliers], optional): The outliers to remove. Defaults to "3 Std Dev Outliers".
            drop_outliers_until_convergence (bool, optional): Whether to drop until convergence. Defaults to False.
            unlevered (bool, optional): Whether to unlever the statistic. Defaults to True.
        """

        # Attributes
        self.Analysis_date = analysis_date
        self.Statistic = statistic
        self.Comps_list = comps_list
        self.Meta_df = pd.concat([meta_df, pd.Series(name="Comperable", index=meta_df.index, data=True)], axis=1)
        self.Main_company = main_company
        self.Frequency = frequency
        self.Period = period
        self.Outliers = outliers
        self.Drop_outliers_until_convergence = drop_outliers_until_convergence
        self.Unlevered = unlevered

        # Get the comps statistic dataframe
        self.Stat_df = self.get_comps_stat_df()

        # Get the analysis dataframe
        self.Analysis_df = self.get_analysis_df()

        # Get the summary table
        self.Summary_df = self.get_summary_table()

    ###################################### Methods ######################################

    ########### __repr__ ###########

    def __repr__(self):
        return f"CompsStatistic(statistic={self.Statistic}, analysis_date={self.Analysis_date}, main_company={self.Main_company}, frequency={self.Frequency}, period={self.Period}, outliers={self.Outliers}, unlevered={self.Unlevered})"

    ########### get_comps_stat_df ###########

    def get_comps_stat_df(self):
        """
        Get the comps statistic dataframe.
        """

        # Get the statistic name
        stat_name = "Volatility" if self.Statistic == "vol" else "Beta"
        stat_name_unlevered = f"Unlevered {stat_name}"

        # Get the statistic dataframe
        stat_df = pd.DataFrame(
            index=[company.Symbol for company in self.Comps_list], columns=[stat_name, stat_name_unlevered]
        ).rename_axis(index="Company", columns=f"{self.Period}, {self.Frequency}, {self.Outliers} removed")

        # Get the statistic for each company
        for company in self.Comps_list:

            # If the company is not comperable, set the statistic to None
            if not self.Meta_df.Comperable[company.Symbol]:
                stat = None
                unlevered_stat = None

            # If the period is not available, set the statistic to None
            elif self.Period not in company.Historical_volatility.Stat_df.index.get_level_values(0):
                stat = None
                unlevered_stat = None

            # If the company is comperable, and the period is available, get the statistic
            else:
                try:
                    stat = (
                        company.Historical_volatility.Stat_df.loc[(self.Period, self.Frequency), self.Outliers]
                        if self.Statistic == "vol"
                        else company.Historical_beta.Stat_df.loc[(self.Period, self.Frequency), self.Outliers]
                    )
                except:
                    raise ValueError(
                        f"The {self.Period}, {self.Frequency}, {self.Outliers} removed {stat_name} for {company.Symbol} is not available. Please check the data."
                    )
                tax_rate = company.Tax_rate
                leverage = company.Leverage

                # If the statistic is volatility, unlever the statistic
                if self.Statistic == "vol":
                    try:
                        unlevered_stat = bv.unlever_vol(stat, leverage)
                    except:
                        unlevered_stat = None

                # If the statistic is beta, unlever the statistic
                elif self.Statistic == "beta":
                    try:
                        unlevered_stat = bv.unlever_beta(stat, leverage, tax_rate)
                    except:
                        unlevered_stat = None

            stat_df.loc[company.Symbol, stat_name] = stat
            stat_df.loc[company.Symbol, stat_name_unlevered] = unlevered_stat

        return stat_df

    ########### get_analysis_df ###########

    def get_analysis_df(self):
        """
        Get the analysis dataframe.
        """
        return pd.DataFrame(
            index=["Value"],
            columns=[
                "Statistic",
                "Analysis Date",
                "Company",
                "Outliers Removed",
                "Drop Outliers Until Convergence",
                "Period",
                "Frequency",
            ],
            data=[
                [
                    (
                        f"Unlevered Volatility"
                        if self.Unlevered and (self.Statistic == "vol")
                        else (
                            "Volatility"
                            if self.Statistic == "vol"
                            else "Unlevered Beta" if self.Unlevered and (self.Statistic == "beta") else "Beta"
                        )
                    ),
                    self.Analysis_date.strftime("%d/%m/%Y"),
                    self.Main_company,
                    self.Outliers,
                    str(self.Drop_outliers_until_convergence),
                    self.Period,
                    self.Frequency,
                ]
            ],
            dtype=str,
        ).T.rename_axis(index="Attribute")

    ########### get_summary_table ###########

    def get_summary_table(self):
        """
        Get the summary table.
        """
        mean = self.Stat_df.mean()
        median = self.Stat_df.median()
        summary_df = (
            pd.concat([mean, median], axis=1)
            .rename(columns={0: "Mean", 1: "Median"})
            .T.rename_axis(index=None, columns=None)
        )
        return summary_df

    ########### update_comperable_comp ###########

    def update_comperable_comp(
        self,
        symbol: Union[str, List[str]] = None,
        ilocs: Union[int, List[int]] = None,
        comperable: Union[bool, List[bool]] = True,
    ):
        """
        Update the comperable companies.

        Args:
            symbol (Union[str, List[str]], optional): The symbol of the company. Defaults to None.
            ilocs (Union[int, List[int]], optional): The index of the company. Defaults to None.
            comperable (Union[bool, List[bool]], optional): Whether the company is comperable. Defaults to True.
        """

        # If a symbol or a list of symbols is provided, update the comperable companies
        if symbol:
            self.Meta_df.loc[symbol, "Comperable"] = comperable

        # If a list of indices is provided, update the comperable companies
        elif ilocs:
            self.Meta_df.loc[self.Meta_df.index[ilocs], "Comperable"] = comperable

        # If neither is provided, raise an error
        else:
            return

        # Update the comperable companies
        self.Stat_df.loc[~self.Meta_df.Comperable] = None

        # Update the summary table with the new comperable companies
        self.Summary_df = self.get_summary_table()

    ########### plot_flag_comps_chart ###########

    def plot_flag_comps_chart(
        self,
        height: int = 7,
        res_increase: int = 2,
        save_path: Optional[Union[str, bytes, os.PathLike]] = None,
        return_buffer: bool = False,
        format_str: str = "{:.2f}",
    ) -> Optional[io.BytesIO]:
        """
        Plot the flag comps chart.

        Args:
            height (int, optional): The height of the chart. Defaults to 7.
            res_increase (int, optional): The increase in resolution. Defaults to 2.
            save_path (Optional[Union[str, bytes, os.PathLike]], optional): The path to save the chart. Defaults to None.
            return_buffer (bool, optional): Whether to return the chart as a buffer. Defaults to False.
            format_str (str, optional): The format of the chart. Defaults to '{:.2f}'.

        Returns:
            Optional[io.BytesIO]: The chart as a buffer.
        """

        # If the ticker column is present, set the index to the ticker column
        if "Ticker" in self.Meta_df.columns:
            meta_df = self.Meta_df.set_index("Ticker")

        # Otherwise, copy the metadata dataframe
        else:
            meta_df = self.Meta_df.copy()

        # Plot the flag comps chart
        return chrt.flag_comps_chart(
            pd.concat([meta_df, self.Stat_df], axis=1),
            statistic=self.Statistic,
            unlevered=self.Unlevered,
            height=height,
            res_increase=res_increase,
            save_path=save_path,
            return_buffer=return_buffer,
            format_str=format_str,
        )

    ########### to_excel ###########

    def to_excel(
        self,
        filename: str = "comps_analysis.xlsx",
        logo_at_beginning: bool = True,
        save_to_file: bool = True,
        return_workbook: bool = False,
    ) -> Optional[openpyxl.workbook.Workbook]:
        """
        Export the comps analysis to an excel file.

        Args:
            filename (str, optional): The name of the excel file. Defaults to "comps_analysis.xlsx".
            logo_at_beginning (bool, optional): Whether to add the logo at the beginning of the excel file. Defaults to True.
            save_to_file (bool, optional): Whether to save the excel file. Defaults to True.
            return_workbook (bool, optional): Whether to return the workbook. Defaults to False.

        Returns:
            Optional[openpyxl.workbook.Workbook]: The workbook.
        """

        # Get the dataframe list
        df_list = [
            self.Meta_df.reset_index(drop=isinstance(self.Meta_df.index, pd.RangeIndex)).set_index("Name"),
            self.Stat_df,
            self.Analysis_df,
        ]

        # Get the figure dictionary
        sheet_name = "Volatility" if self.Statistic == "vol" else "Beta"
        figure_dict = {
            sheet_name: self.plot_flag_comps_chart(
                height=7,
                res_increase=1.5,
                return_buffer=True,
                format_str="{:.2%}" if self.Statistic == "vol" else "{:.2f}",
            ),
        }

        # Export the dataframe to an excel file
        return csxl.write_CS_excel(
            data=df_list,
            filename=filename,
            sheet_name=sheet_name,
            logo_at_beginning=logo_at_beginning,
            use_index=[not isinstance(df.index, pd.RangeIndex) for df in df_list],
            figure_dict=figure_dict,
            save_to_file=save_to_file,
            return_workbook=return_workbook,
        )


#######################################################################
# Class - CompsAnalysis
#######################################################################


class CompsAnalysis:
    def __init__(
        self,
        analysis_date: pd.Timestamp = None,
        main_company: Company = None,
        comps_list: List[Company] = [],
        description: str = None,
        dfs_dict: Dict[str, pd.DataFrame] = {},
        documentation: str = None,
        symbol: str = None,
        comps_file: str = None,
        comps_sheet: str = "Historical_prices",
        comps_meta_df: pd.DataFrame = None,
        comps_dates: pd.DataFrame = None,
        comps_prices: pd.DataFrame = None,
        comps_market: pd.DataFrame = None,
        tickers_list: List[str] = [],
        from_yahoo: bool = False,
        period: Dict[Literal["vol", "beta"], float] = {"vol": "5 Years", "beta": "5 Years"},
        frequency: Dict[Literal["vol", "beta"], Literal["Daily", "Weekly", "Monthly"]] = {
            "vol": "Daily",
            "beta": "Daily",
        },
        outliers: Dict[Literal["vol", "beta"], float] = {"vol": "3 Std Dev Outliers", "beta": "3 Std Dev Outliers"},
        drop_outliers_until_convergence: Dict[Literal["vol", "beta"], bool] = {"vol": False, "beta": False},
        unlevered: Dict[Literal["vol", "beta"], bool] = {"vol": True, "beta": True},
    ):
        """
        Comps Analysis Object
        This object is used to calculate the volatility of a company's stock price, based on the comps analysis.
        It can be used to calculate the volatility or the beta of a company's stock price.

        Args:

        analysis_date (pd.Timestamp, optional): The date of the analysis. Defaults to None.
        main_company (Company, optional): The main company. Defaults to None.
        comps_list (List[Company], optional): The list of comps. Defaults to [].
        description (str, optional): The description of the comps. Defaults to None.
        dfs_dict (Dict[str, pd.DataFrame], optional): The dictionary of the comps. Defaults to {}.
        documentation (str, optional): The documentation of the comps. Defaults to None.
        symbol (str, optional): The symbol of the company. Defaults to None.
        comps_meta_df (pd.DataFrame, optional): The metadata of the comps. Defaults to None.
        comps_dates (pd.DataFrame, optional): The dates of the comps. Defaults to None.
        comps_prices (pd.DataFrame, optional): The prices of the comps. Defaults to None.
        comps_market (pd.DataFrame, optional): The comps market. Defaults to None.
        tickers (List[str], optional): The list of tickers. Defaults to None.
        from_yahoo (bool, optional): Whether to get the data from Yahoo. Defaults to False.
        period (Dict[Literal["vol", "beta"], float], optional): The period of the comps. Defaults to {"vol": 5.0, "beta": 5.0}.
        frequency (Dict[Literal["vol", "beta"], Literal["Daily", "Weekly", "Monthly"]], optional): The frequency of the comps. Defaults to {"vol": "Daily", "beta": "Daily"}.
        outliers (Dict[Literal["vol", "beta"], float], optional): The number of standard deviations to consider for outliers. Defaults to {"vol": None, "beta": None}.
        drop_outliers_until_convergence (Dict[Literal["vol", "beta"], bool], optional): Whether to drop outliers until convergence. Defaults to {"vol": False, "beta": False}.
        unlevered (Dict[Literal["vol", "beta"], bool], optional): Whether to unlever the volatility. Defaults to {"vol": True, "beta": True}.
        """
        start_time = time.time()

        ####################
        # Valuation Data
        ####################
        self.Analysis_date = analysis_date
        self.Main_company = main_company
        self.Comps_list = comps_list
        self.Description = description
        self.Dfs_dict = dfs_dict
        self.Documentation = documentation
        self.Symbol = symbol
        self.Comps_file = comps_file
        self.Comps_sheet = comps_sheet

        ####################
        # Valuation Data
        ####################
        self.Outliers = outliers
        self.Drop_outliers_until_convergence = drop_outliers_until_convergence
        self.Period = period
        self.Frequency = frequency
        self.Unlevered = unlevered

        ####################
        # Comps Data
        ####################

        param_time = time.time()
        file_time = param_time
        companies_time = param_time

        # if from_yahoo is True, get the data from Yahoo
        if from_yahoo:
            self.Comps_list, self.Meta_df, self.Prices_df, self.Market_df = self.get_comps_from_yahoo(tickers_list)
            self.Dates_df, self.Workbook = None, None

        # If the comps file is provided, get the comps data from the excel file
        elif comps_file:
            self.Meta_df, self.Prices_df, self.Dates_df, self.Market_df = self.get_comps_data_from_excel(
                comps_file, comps_sheet
            )
            file_time = time.time()

            # self.Meta_df['Tax'] = self.Meta_df['Country'].map(TAX_RATES['Tax']).astype(float)
            self.Meta_df["Tax"] = self.Meta_df.Country.map(
                fetchers.get_tax_rates_from_CSDB(
                    country_codes=self.Meta_df["Country"].tolist(), years=min(self.Analysis_date.year, 2023)
                ).set_index("code")["tax_rate"] / 100
            )
            self.Meta_df = self.Meta_df.set_index("Ticker").rename_axis(index="Ticker")
            self.Workbook = openpyxl.load_workbook(comps_file, data_only=True)

            # Create the comps list
            self.Comps_list = [
                Company(
                    analysis_date=self.Analysis_date,
                    leverage=self.Meta_df.Leverage.fillna(0)[sheet_name],
                    tax_rate=self.Meta_df.Tax.fillna(0)[sheet_name],
                    country=self.Meta_df.Country.fillna("")[sheet_name],
                    company_ws=self.Workbook[sheet_name],
                    prices_df=bv.get_comps_prices_data_indexed_by_date(
                        dates_series=self.Dates_df[sheet_name],
                        pps_series=self.Prices_df[sheet_name],
                        market_series=(
                            None if not isinstance(self.Market_df, pd.DataFrame)
                            else (self.Market_df[sheet_name] if sheet_name in self.Market_df.columns
                                  else self.Market_df.iloc[:, -1])
                        ),
                    ),
                )
                for sheet_name in self.Workbook.sheetnames
                if sheet_name in self.Meta_df.index
            ]
            companies_time = time.time()
        # Otherwise, get the comps data from the provided dataframes

        else:
            self.Prices_df = comps_prices.copy() if isinstance(comps_prices, pd.DataFrame) else None
            self.Dates_df = comps_dates.copy() if isinstance(comps_dates, pd.DataFrame) else None
            self.Market_df = comps_market.copy() if isinstance(comps_market, pd.DataFrame) else None
            self.Meta_df = comps_meta_df.copy() if isinstance(comps_meta_df, pd.DataFrame) else None
            self.Comps_list = comps_list
            self.Workbook = None

        ####################
        # Comps Analysis Results
        ####################

        # Create the comps volatility statistic
        self.Comps_volatility: CompsStatistic = (
            None
            if self.Comps_list == []
            else CompsStatistic(
                statistic="vol",
                analysis_date=self.Analysis_date,
                comps_list=self.Comps_list,
                meta_df=self.Meta_df,
                main_company=self.Main_company,
                frequency=self.Frequency["vol"],
                period=self.Period["vol"],
                outliers=self.Outliers["vol"],
                drop_outliers_until_convergence=self.Drop_outliers_until_convergence["vol"],
                unlevered=self.Unlevered["vol"],
            )
        )
        volatility_time = time.time()

        # Create the comps beta statistic
        self.Comps_beta: CompsStatistic = (
            None
            if self.Comps_list == []
            else CompsStatistic(
                statistic="beta",
                analysis_date=self.Analysis_date,
                comps_list=self.Comps_list,
                meta_df=self.Meta_df,
                main_company=self.Main_company,
                frequency=self.Frequency["beta"],
                period=self.Period["beta"],
                outliers=self.Outliers["beta"],
                drop_outliers_until_convergence=self.Drop_outliers_until_convergence["beta"],
                unlevered=self.Unlevered["beta"],
            )
        )
        beta_time = time.time()

        print(f"Params time: {param_time - start_time:.2f} seconds")
        print(f"File time: {file_time - param_time:.2f} seconds")
        print(f"Companies time: {companies_time - file_time:.2f} seconds")
        print(f"Volatility time: {volatility_time - companies_time:.2f} seconds")
        print(f"Beta time: {beta_time - volatility_time:.2f} seconds")

    ############################# Methods #############################

    ########### get_comps_data_from_yahoo ###########

    def get_comps_from_yahoo(self, tickers_list: List[str]):
        """
        Get comps from Yahoo Finance
        :param tickers_list: list of tickers
        :param valuation_date: date to get the data
        :return: list of Company objects
        """

        if not isinstance(tickers_list, list):
            if isinstance(tickers_list, str):
                tickers_list = tickers_list.split(" ")
            else:
                raise ValueError("tickers_list must be a list of strings or a string")

        # Initialize the list of companies and dataframes, Meta_df, Prices_meta_df, Market_meta_df
        comps_list = []
        Meta_df = pd.DataFrame(
            columns=["Name", "Country", "Exchange", "EV", "Net_debt", "Leverage", "Index", "Index_ticker", "Tax"]
        ).rename_axis("Ticker")
        Prices_meta_df = pd.DataFrame()
        Market_meta_df = pd.DataFrame()

        # Loop through the tickers and get the data
        for ticker in tickers_list:

            # Get the ticker object
            ticker_obj = yf.Ticker(ticker)

            # Set attributes for Meta_df
            EV = ticker_obj.info.get("enterpriseValue", None)
            Name = ticker_obj.history_metadata["shortName"]
            Net_debt = ticker_obj.info["totalDebt"]
            Leverage = Net_debt / EV
            Country = COUNTRIES_MAP.code[COUNTRIES_MAP.country == ticker_obj.info["country"]].values[0]
            Exchange = ticker_obj.history_metadata["fullExchangeName"]
            Index = INDEXES.loc[INDEXES["Exchange"] == Exchange, "Name"].values[0]
            Index_ticker = INDEXES.loc[INDEXES["Exchange"] == Exchange, "Ticker"].values[0]
            Tax = fetchers.get_tax_rates_from_CSDB(countries=ticker_obj.info["country"])["tax_rate"].values[0] / 100

            # Set additional attributes for Company object
            Industry = ticker_obj.info.get("industry", None)
            Description = ticker_obj.info.get("longBusinessSummary", None)
            Website = ticker_obj.info.get("website", None)
            Currency = ticker_obj.info.get("currency", None)

            # Get the prices and market data
            Prices_series = yf.download([ticker], period="5y", end=self.Analysis_date).Close
            Prices_series.index = pd.to_datetime(Prices_series.index)
            Market_series = yf.download([Index_ticker], period="5y", end=self.Analysis_date).Close
            Market_series.index = pd.to_datetime(Market_series.index)

            # Get Prices_df for Company object
            Prices_df = Prices_series.rename(columns={ticker: "Price"})
            Prices_df["Market"] = Market_series

            # Concatenate the data to Meta_df, Prices_meta_df, and Market_meta_df
            Prices_meta_df = pd.concat([Prices_meta_df, Prices_series], axis=1)
            Market_meta_df = pd.concat([Market_meta_df, Market_series], axis=1)
            Meta_df.loc[ticker] = pd.Series(
                {
                    "Name": Name,
                    "Country": Country,
                    "Exchange": Exchange,
                    "EV": EV,
                    "Net_debt": Net_debt,
                    "Leverage": Leverage,
                    "Index": Index,
                    "Index_ticker": Index_ticker,
                    "Tax": Tax,
                }
            )

            # Create the Company object and append it to the comps_list
            comps_list.append(
                Company(
                    name=ticker_obj.history_metadata["shortName"],
                    symbol=ticker,
                    analysis_date=pd.to_datetime(self.Analysis_date),
                    country=Country,
                    industry=Industry,
                    description=Description,
                    exchange=Exchange,
                    website=Website,
                    currency=Currency,
                    leverage=Leverage,
                    tax_rate=Tax,
                    balance_sheet=ticker_obj.quarterly_balance_sheet,
                    income_statement=ticker_obj.quarterly_income_stmt,
                    prices_df=Prices_df,
                )
            )

        return comps_list, Meta_df, Prices_meta_df, Market_meta_df

    ########### get_comps_data_from_excel ###########

    @staticmethod
    def get_comps_data_from_excel(comps_file: Union[str, BytesIO], comps_sheet: str):
        """
        Get the comps data from an excel file.

        Args:
            comps_file (Union[str, BytesIO]): The path to the excel file.
            comps_sheet (str): The sheet name of the comps.

        Returns:
            List[pd.DataFrame]: The comps data.
        """

        # Read the excel file
        sheet_df = pd.read_excel(comps_file, comps_sheet)

        # Extract metadata table (first 9 columns, dropping completely empty rows at the end)
        meta_df = sheet_df.iloc[:, 0:9].dropna(how="all")
        n_comps = len(meta_df)

        # Extract prices, dates, and market tables using layout offsets based on n_comps
        prices_df = sheet_df.iloc[:, 10:10+n_comps]
        dates_df = sheet_df.iloc[:, 10+n_comps+1:10+2*n_comps+1]
        market_df = sheet_df.iloc[:, 10+2*n_comps+2:10+3*n_comps+2]

        # Extract columns/tickers from the metadata table
        columns = meta_df.Ticker.values
        meta_df = meta_df.astype({"Leverage": float})

        # Set the columns of the subtables to the matching peer tickers
        prices_df.columns = columns
        dates_df.columns = columns
        market_df.columns = columns

        # Return the tables as list: [Meta_df, Prices_df, Dates_df, Market_df]
        return [meta_df, prices_df, dates_df, market_df]

    ########### get_analysis_df ###########

    def get_analysis_df(self, statistic: Literal["vol", "beta"]):
        """
        Get the analysis dataframe.

        Args:
            statistic (Literal["vol", "beta"]): The statistic to calculate.

        Returns:
            pd.DataFrame: The analysis dataframe.
        """

        # Get the analysis dataframe
        self.Analysis_df = pd.DataFrame(
            index=["Value"],
            columns=[
                "Statistic",
                "Analysis Date",
                "Company",
                "Symbol",
                "Outliers Removed",
                "Drop Outliers Until Convergence",
                "Period",
                "Frequency",
            ],
            data=[
                [
                    (
                        "Unlevered Volatility"
                        if (statistic == "vol") and self.Unlevered
                        else (
                            "Volatility"
                            if statistic == "vol"
                            else "Unlevered Beta" if self.Unlevered[statistic] else "Beta"
                        )
                    ),
                    self.Analysis_date.strftime("%d/%m/%Y"),
                    self.Main_company,
                    self.Symbol,
                    self.Outliers[statistic],
                    str(self.Drop_outliers_until_convergence[statistic]),
                    f"{self.Period[statistic]} Years",
                    self.Frequency[statistic],
                ]
            ],
            dtype=str,
        ).T.rename_axis(index="Attribute")

    ########### __repr__ ###########

    def __repr__(self):
        return f"CompsAnalysis(analysis_date={self.Analysis_date}, main_company={self.Main_company})"

    ########### to_pickle ###########

    def to_pickle(self, filename: str = None):
        if filename:
            file_name = filename
        else:
            name_str = self.Main_company.Name if isinstance(self.Main_company, Company) else self.Main_company
            file_name = f"{name_str}_comps_analysis.pkl"
        pd.to_pickle(self, file_name)

    ########### to_json ###########

    def to_json(self, include_workspace_state=False) -> str:
        """
        Serialize the CompsAnalysis object to a JSON string.
        """
        import json
        
        # Serialize DataFrames using orient='split'
        meta_json = self.Meta_df.to_json(orient='split', date_format='iso') if isinstance(self.Meta_df, pd.DataFrame) else None
        prices_json = self.Prices_df.to_json(orient='split', date_format='iso') if isinstance(self.Prices_df, pd.DataFrame) else None
        dates_json = self.Dates_df.to_json(orient='split', date_format='iso') if isinstance(self.Dates_df, pd.DataFrame) else None
        market_json = self.Market_df.to_json(orient='split', date_format='iso') if isinstance(self.Market_df, pd.DataFrame) else None
        
        # Serialize Comps List
        comps_list_data = []
        for company in self.Comps_list:
            comp_data = {
                "name": company.Name,
                "symbol": company.Symbol,
                "analysis_date": company.Analysis_date.isoformat() if isinstance(company.Analysis_date, pd.Timestamp) else None,
                "industry": company.Industry,
                "website": company.Website,
                "description": company.Description,
                "exchange": company.Exchange,
                "country": company.Country,
                "currency": company.Currency,
                "leverage": company.Leverage,
                "tax_rate": company.Tax_rate,
                "balance_sheet": company.Balance_sheet.to_json(orient='split', date_format='iso') if isinstance(company.Balance_sheet, pd.DataFrame) else None,
                "income_statement": company.Income_statement.to_json(orient='split', date_format='iso') if isinstance(company.Income_statement, pd.DataFrame) else None,
                "prices_df": company.Prices_df.to_json(orient='split', date_format='iso') if isinstance(company.Prices_df, pd.DataFrame) else None
            }
            if include_workspace_state:
                comp_data["statistics"] = {
                    key: history.Stat_df.reset_index().to_json(orient="split", double_precision=15)
                    for key, history in (("vol", company.Historical_volatility), ("beta", company.Historical_beta))
                    if history is not None and isinstance(history.Stat_df.index, pd.MultiIndex)
                }
            comps_list_data.append(comp_data)
            
        data = {
            "analysis_date": self.Analysis_date.isoformat() if isinstance(self.Analysis_date, pd.Timestamp) else None,
            "main_company": self.Main_company,
            "symbol": self.Symbol,
            "description": self.Description,
            "documentation": self.Documentation,
            "meta_df": meta_json,
            "prices_df": prices_json,
            "dates_df": dates_json,
            "market_df": market_json,
            "period": self.Period,
            "frequency": self.Frequency,
            "outliers": self.Outliers,
            "drop_outliers_until_convergence": self.Drop_outliers_until_convergence,
            "unlevered": self.Unlevered,
            "comps_list": comps_list_data
        }
        if include_workspace_state:
            data["peer_inclusion"] = {
                key: {str(ticker): bool(value) for ticker, value in stat.Meta_df.Comperable.items()}
                for key, stat in (("vol", self.Comps_volatility), ("beta", self.Comps_beta))
            }
        return json.dumps(data, indent=2)

    ########### from_json ###########

    @classmethod
    def from_json(cls, json_str: str) -> 'CompsAnalysis':
        """
        Deserialize a JSON string to a CompsAnalysis object.
        """
        import json
        from io import StringIO
        data = json.loads(json_str)
        
        # Deserialize basic attributes
        analysis_date = pd.to_datetime(data["analysis_date"]) if data["analysis_date"] else None
        main_company = data["main_company"]
        symbol = data["symbol"]
        description = data["description"]
        documentation = data["documentation"]
        
        # Deserialize DataFrames using StringIO
        meta_df = pd.read_json(StringIO(data["meta_df"]), orient='split') if data["meta_df"] else None
        prices_df = pd.read_json(StringIO(data["prices_df"]), orient='split') if data["prices_df"] else None
        dates_df = pd.read_json(StringIO(data["dates_df"]), orient='split') if data["dates_df"] else None
        market_df = pd.read_json(StringIO(data["market_df"]), orient='split') if data["market_df"] else None
        
        if prices_df is not None:
            prices_df.index = pd.to_datetime(prices_df.index)
            prices_df.index.name = "Date"
        if dates_df is not None:
            dates_df.index = pd.to_datetime(dates_df.index)
            dates_df.index.name = "Date"
        if market_df is not None:
            market_df.index = pd.to_datetime(market_df.index)
            market_df.index.name = "Date"
            
        comps_list = []
        for comp_data in data["comps_list"]:
            comp_date = pd.to_datetime(comp_data["analysis_date"]) if comp_data["analysis_date"] else None
            
            comp_prices = pd.read_json(StringIO(comp_data["prices_df"]), orient='split') if comp_data["prices_df"] else None
            if comp_prices is not None:
                comp_prices.index = pd.to_datetime(comp_prices.index)
                comp_prices.index.name = "Date"
                
            comp = Company(
                name=comp_data["name"],
                symbol=comp_data["symbol"],
                analysis_date=comp_date,
                industry=comp_data["industry"],
                website=comp_data["website"],
                description=comp_data["description"],
                exchange=comp_data["exchange"],
                country=comp_data["country"],
                currency=comp_data["currency"],
                leverage=comp_data["leverage"],
                tax_rate=comp_data["tax_rate"],
                balance_sheet=pd.read_json(StringIO(comp_data["balance_sheet"]), orient='split') if comp_data["balance_sheet"] else None,
                income_statement=pd.read_json(StringIO(comp_data["income_statement"]), orient='split') if comp_data["income_statement"] else None,
                prices_df=comp_prices,
                cached_statistics={
                    key: pd.read_json(StringIO(frame), orient="split", dtype=False).set_index(["Period", "Frequency"])
                    for key, frame in comp_data.get("statistics", {}).items()
                },
            )
            comps_list.append(comp)
            
        obj = cls(
            analysis_date=analysis_date,
            main_company=main_company,
            symbol=symbol,
            description=description,
            documentation=documentation,
            comps_list=comps_list,
            comps_prices=prices_df,
            comps_dates=dates_df,
            comps_market=market_df,
            comps_meta_df=meta_df,
            period=data["period"],
            frequency=data["frequency"],
            outliers=data["outliers"],
            drop_outliers_until_convergence=data["drop_outliers_until_convergence"],
            unlevered=data["unlevered"]
        )
        for key, stat in (("vol", obj.Comps_volatility), ("beta", obj.Comps_beta)):
            flags = data.get("peer_inclusion", {}).get(key, {})
            if flags:
                stat.Meta_df["Comperable"] = [flags.get(str(ticker), True) for ticker in stat.Meta_df.index]
                stat.Stat_df = stat.get_comps_stat_df()
                stat.Summary_df = stat.get_summary_table()
        return obj
