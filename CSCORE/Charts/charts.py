import io
import os
from pathlib import Path
from typing import List, Optional, Tuple, Union, Literal
import base64

import matplotlib as mpl
import matplotlib.colors as mcolors
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pycountry
from io import BytesIO
from typing import Literal
import plotly.graph_objects as go
from plotly.subplots import make_subplots
# import libs:
import pandas as pd
import seaborn as sns

# from aenum import NamedConstant, NoAlias
from matplotlib.offsetbox import AnnotationBbox, OffsetImage

import CSCORE.Estimations.beta_vol as bv
import CSCORE.Data.API.fetchers as fetchers

from importlib.resources import files


##############################################################################
# Constants
##############################################################################

################ Variables ################
__FONT__: fm.FontProperties = fm.FontProperties(fname=fm.FontManager().findfont(prop="Noto Sans"))
__GR__: float = 1.6180399
__MARKERS__: List[str] = ["None", "1 Year", "2 Years", "3 Years", "4 Years", "5 Years"]
__PERIODS_STD__: List[str] = ["Daily", "Weekly", "Monthly"]

############## DataFrames ################
COLORS: pd.DataFrame = pd.DataFrame(
    index=["regular", "alpha"],
    data={
        "Daily": ["#00a5cb", "#55c2e4"],
        "Weekly": ["#73ae4c", "#a8cb63"],
        "Monthly": ["#e18c4b", "#f8ac50"],
    },
)

#############################################################################
# CSAIL Chart Framework
#############################################################################


def initialize_plt_frame(
    nrows: int = 1,
    ncols: int = 1,
    height: float = 5,
    title: str = None,
    xlabel: str = None,
    ylabel: str = None,
    x_ticks: list = None,
    y_ticks: list = None,
    x_tick_labels: list = None,
    y_tick_labels: list = None,
) -> Tuple[plt.Figure, plt.Axes]:
    """
    Initialize the plot frame with the given parameters.
    Args:
        nrows (int): Number of rows in the plot.
        ncols (int): Number of columns in the plot.
        height (float): Height of the plot.
        title (str): Title of the plot.
        xlabel (str): X-axis label.
        ylabel (str): Y-axis label.
        x_ticks (list): X-axis ticks.
        y_ticks (list): Y-axis ticks.
        x_tick_labels (list): X-axis tick labels.
        y_tick_labels (list): Y-axis tick labels.
    Returns:
        Tuple[plt.Figure, plt.Axes]: Figure and Axes objects.
    """

    # Create the plot frame
    fig, ax = plt.subplots(nrows=nrows, ncols=ncols, figsize=(height * __GR__, height), dpi=150)
    w = 0.4
    _ = ax.spines["top"].set_visible(False)
    _ = ax.spines["right"].set_visible(False)
    _ = ax.spines["bottom"].set_visible(True)
    _ = ax.spines["left"].set_visible(False)
    _ = ax.margins(x=0, y=0)

    # Set the grid and the bars for the plot
    _ = ax.grid("--", linewidth=0.2, alpha=0.5)

    # Set the title and labels for the plot
    if title:
        _ = fig.suptitle(title, fontsize=20, fontproperties=__FONT__)
    if xlabel:
        _ = ax.set_xlabel(xlabel, fontsize=20, fontproperties=__FONT__)
    if ylabel:
        _ = ax.set_ylabel(ylabel, fontsize=20, fontproperties=__FONT__)
    if x_ticks:
        _ = ax.set_xticks(x_ticks)
    if y_ticks:
        _ = ax.set_yticks(y_ticks)
    if x_tick_labels:
        _ = ax.set_xticklabels(x_tick_labels)
    if y_tick_labels:
        _ = ax.set_yticklabels(y_tick_labels)

    # Set the ticks and labels for the plot
    _ = ax.tick_params(axis="both", which="both", length=0)

    # Set the font properties for the plot
    for tick in ax.get_xticklabels():
        tick.set_fontproperties(__FONT__)
    for tick in ax.get_yticklabels():
        tick.set_fontproperties(__FONT__)

    # Set the figure size
    _ = fig.set_size_inches(height * __GR__, height)
    _ = fig.set_dpi(150)
    _ = fig.set_figheight(height)
    _ = fig.set_figwidth(height * __GR__)

    return fig, ax


############################################################################################################
# Historical Volatility Plot
############################################################################################################


def historical_vol_plot(
    prices_df: pd.DataFrame, frequency="weekly", height=5, return_fig=False
) -> Optional[plt.Figure]:
    """
    The function recieves prices_df, a DataFrame indexed by date, with a column for the price of the stock, and an optional column for the price of the market.
    The function outputs a plot of the historical volatility of the stock.

    Args:
        prices_df (pd.DataFrame): A DataFrame indexed by date, with a column for the price of the stock.
        frequency (str, optional): The frequency of the data. Defaults to "weekly".
        height (int, optional): The height of the plot. Defaults to 5.
        return_fig (bool, optional): Whether to return the figure. Defaults to False.

    Returns:
        fig (Optional[plt.Figure]): The figure of the plot.
    """
    # The data
    df: pd.DataFrame = pd.DataFrame({"Date": prices_df.index.to_series(), "Price": prices_df.Price})
    df["Returns"] = np.log((df.Price / df.Price.shift(1)).fillna(1))
    df["Cum returns"] = df.Price / df.Price.iloc[0] - 1

    std: List[float] = []  # a list for the std series
    history: List[float] = []  # a list for the number of time intervals
    annualized_factor: int = 1  # a factor for annualized volatility

    for i in range(0, len(df), 5):
        history = history + [len(df) - i]
        if frequency == "yearly":
            annualized_factor = 1
            time_step = "Years"
        elif frequency == "monthly":
            annualized_factor = 12
            time_step = "Months"
        elif frequency == "weekly":
            annualized_factor = 52
            time_step = "Weeks"
        else:
            annualized_factor = 252
            time_step = "Days"

        std.append(np.std(df["Returns"].iloc[i:]) * annualized_factor**0.5)

    # Define volatility chart
    vol_chart: pd.DataFrame = pd.DataFrame(columns=[time_step + " in calculation", "Volatiltiy"])
    vol_chart[time_step + " in calculation"] = history
    vol_chart["Volatility"] = std

    # Calculate the benchmark
    benchmark: int = int(np.round(np.mean(std), 2) * 100)
    vol_chart["Benchmark"] = benchmark

    # the plot
    fig, ax = plt.subplots(1, 1, figsize=(height * __GR__, height))
    _ = ax.spines["top"].set_visible(False)
    _ = ax.spines["right"].set_visible(False)
    _ = ax.spines["bottom"].set_color("black")
    _ = ax.spines["left"].set_color("black")

    _ = ax.margins(x=0, y=0)
    _ = ax.grid("--", linewidth=0.2, alpha=0.5)
    _ = ax.invert_xaxis()
    _ = ax.plot(
        vol_chart[time_step + " in calculation"].values,
        vol_chart["Benchmark"].values,
        "--",
        linewidth=3,
        color="black",
        label=str(benchmark) + "%",
    )
    _ = ax.plot(
        vol_chart[time_step + " in calculation"].values,
        vol_chart["Volatility"].values * 100,
        linewidth=3,
        color="firebrick",
        alpha=0.7,
        label="Historical volatiltiy",
    )
    _ = ax.fill_between(
        vol_chart[time_step + " in calculation"],
        vol_chart["Benchmark"],
        vol_chart["Volatility"] * 100,
        color="firebrick",
        alpha=0.2,
    )

    tick_spacing = np.round((np.max(std) - np.min(std)) / 10, 2) * 100
    _ = ax.yaxis.set_major_locator(mtick.MultipleLocator(tick_spacing))
    _ = ax.tick_params(axis="both", which="both", length=0)

    _ = ax.yaxis.set_major_formatter(mtick.PercentFormatter())

    legend = _ = ax.legend(loc="best", prop={"family": "sans-serif", "size": 12}, frameon=False)
    legend.get_frame().set_facecolor("none")

    tick_spacing = tick_spacing = int(np.round(len(history) / 7, 0))
    _ = ax.xaxis.set_major_locator(mtick.MultipleLocator(tick_spacing))

    _ = ax.set_xlabel(time_step + " in volatility calculation", fontsize=20, fontproperties=__FONT__)
    _ = ax.set_ylabel("Historical volatility", fontsize=20, fontproperties=__FONT__)

    for tick in ax.get_xticklabels():
        tick.set_fontproperties(__FONT__)
    for tick in ax.get_yticklabels():
        tick.set_fontproperties(__FONT__)

    plt.savefig("vol_series.png", dpi=300, bbox_inches="tight")
    if return_fig:
        return fig
    else:
        plt.show()


############################################################################################################
# Time Series Plot
############################################################################################################


def time_series_plot(
    prices_df: pd.DataFrame,
    height: float = 5,
    fill_with_color: bool = True,
    z=None,
    currency: str = "USD",
    return_fig: bool = False,
):
    """
    The function receives a time series DataFrame and outputs a time series line chart
    Args:
    prices_df: The DataFrame with the dates and prices
    height: The height of the chart
    fill_with_color: If True, the chart will be filled with a color gradient

    # used libs:
    mpl.rcParams["axes.unicode_minus"] = False
    """

    cmap2 = mpl.cm.Greens
    cmap1 = mpl.cm.get_cmap("Reds_r")

    __GR__ = 1.61233

    # The data
    df = pd.DataFrame({"Date": prices_df.index.to_series(), "Price": prices_df.Price})
    df["Returns"] = np.log((df.Price / df.Price.shift(1)).fillna(1))
    df["Cum returns"] = df.Price / df.Price.iloc[0] - 1

    # Setting the color map and axis
    x = df["Date"]
    y = df["Price"]
    if fill_with_color:
        if z == None:
            z = df["Cum returns"] * 100
        mid_z = np.max(z) - (np.max(z) - np.min(z)) / 2
        tick_size = (np.max(z) - np.min(z)) / 256

        shift = int(mid_z / tick_size)
        if shift > 128:
            shift = 128
        elif shift < -128:
            shift = -128
        colors1 = cmap1(np.linspace(0.0, 0.8, 128 - shift))
        colors2 = cmap2(np.linspace(0.2, 1, 128 + shift))

        # combine them and build a new colormap
        cmap = np.vstack((colors1, colors2))
        cmap = mcolors.LinearSegmentedColormap.from_list("my_colormap", cmap)
        normalize = mpl.colors.Normalize(vmin=z.min(), vmax=z.max())

    # The plot
    fig, ax = plt.subplots(1, 1, figsize=(height * __GR__, height))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color("black")
    ax.spines["left"].set_color("black")
    ax.margins(x=0, y=0)

    if fill_with_color:
        ax.plot(df.Date.values, df.Price.values, "--", linewidth=2, color="black", label="Close price")
        npts = len(df.index)
        for i in range(npts - 1):
            plt.fill_between([x[i], x[i + 1]], [y[i], y[i + 1]], color=cmap(normalize(z[i])))

        cbax = fig.add_axes([0.95, 0.12, 0.05, 0.78])
        cb = mpl.colorbar.ColorbarBase(cbax, cmap=cmap, norm=normalize, orientation="vertical")
        cb.set_label("Cumulative Returns", rotation=270, labelpad=15, fontsize=20, fontproperties=__FONT__)

        tick_spacing = int((np.max(z) - np.min(z)) / 10)
        cb.ax.yaxis.set_major_locator(mtick.MultipleLocator(tick_spacing))
        cb.ax.tick_params(axis="both", which="both", length=0)

        cb.ax.yaxis.set_major_formatter(mtick.PercentFormatter())
        for tick in cb.ax.get_yticklabels():
            tick.set_fontproperties(__FONT__)
    else:
        ax.plot(df.Date.values, df.Price.values, "-", linewidth=2, color="#55c2e4", label="Close price")

    tick_spacing = np.round((np.max(y) - np.min(y)) / 10, 2)
    ax.yaxis.set_major_locator(mtick.MultipleLocator(tick_spacing))
    ax.tick_params(axis="both", which="both", length=0, pad=7)

    legend = ax.legend(loc="best", prop={"family": "sans-serif", "size": 12}, frameon=False)
    legend.get_frame().set_facecolor("none")

    tick_spacing = tick_spacing = int(np.round(len(x) / 7, 0))
    ax.xaxis.set_major_locator(mtick.MultipleLocator(tick_spacing))

    ax.set_xlabel("Time", fontsize=20, fontproperties=__FONT__)
    ax.set_ylabel("Stock price (" + currency + ")", fontsize=20, fontproperties=__FONT__)

    for tick in ax.get_xticklabels():
        tick.set_fontproperties(__FONT__)
    for tick in ax.get_yticklabels():
        tick.set_fontproperties(__FONT__)
    # bbox_inches = "tight"
    plt.savefig("time_series.png", dpi=300, bbox_inches="tight")
    if return_fig:
        return fig
    else:
        plt.show()


def get_flag(name_iso: str, flag_df: pd.DataFrame):
    """Get a flag image object

    Args:
        name_iso (str): name of country, 2-digit or 3-digit ISO code.
        flag_df (pd.DataFrame): DataFrame containing flag images.

    Returns:
        object: image object
    """
    if len(name_iso) not in [2, 3]:
        raise ValueError("Expected name_iso to be 2 or 3 digit ISO code. Got '{name_iso}'")
    if len(name_iso) == 3:
        name_iso = pycountry.countries.get(alpha_3=name_iso).alpha_2
    
    # Fetch the flag image for Israel
    flag_bytes = flag_df.loc[name_iso, 'data']
    image_bytes = base64.b64decode(flag_bytes)

    # Create a buffer from the image bytes
    flag_buffer = BytesIO(image_bytes)
    flag_buffer.seek(0)

    im = plt.imread(flag_buffer)
    return im


###############################################################################
# Flags Chart
###############################################################################


def flag_comps_chart(
    comps_df: pd.DataFrame,
    statistic: Literal["vol", "beta"],
    unlevered: bool = True,
    height: int = 7,
    res_increase: int = 5,
    save_path: Optional[Union[str, bytes, os.PathLike]] = None,
    return_buffer: bool = False,
    format_str: str = "{:.2f}",
) -> Optional[io.BytesIO]:
    """Create a flags chart of the given values. values, countries and comp_names must be of equal lengths.

    Args:
        values (iterable[float]): Values of companies to plot (beta, volatility).
        countries (iterable[2-digit ISO]): countries of the companies.
        comp_names (iterable[str]): company names.
        height (int, optional): height of the chart. Defaults to 7.
        res_increase (int, optional): resolution increase over default. Defaults to 5.
        save_path (path-like, optional): Save the fig to given path. None - not saving. Defaults to None.
        buffer (bool, optional): return bytes buffer. Defaults to False.
        format_str (str, optional): format values - insert '{:.2%}' for vol. Defaults to '{:.2f}'.

    Returns:
        [buffer] : bytes buffer of the figure, if `return_buffer` is True, else None.
    """

    # Verify inputs
    if (
        not ("Country" in comps_df.columns)
        and ("Name" in comps_df.columns)
        and (("Volatility" in comps_df.columns) or ("Unlevered Volatility" in comps_df.columns))
    ):
        raise ValueError("Expected 'Country', 'Name' and 'Volatility' or 'Unlevered Volatility' columns in comps_df.")

    col_name = "Volatility" if statistic == "vol" else "Beta" if statistic == "beta" else None
    if col_name is None:
        raise ValueError("Expected 'Volatility' or 'Beta' column in comps_df.")

    # Create a copy of the comps_df, and get the values, countries and comp_names
    COMPS_DF: pd.DataFrame = comps_df.copy()
    values = COMPS_DF[col_name] if not unlevered else COMPS_DF[f"Unlevered {col_name}"]
    slice_na = values.notna()

    # Drop the rows with na values
    COMPS_DF = COMPS_DF[slice_na]
    countries = COMPS_DF.Country.values
    comp_names = COMPS_DF.Name.values
    values = values[slice_na].values

    # Get necessary flag images from CSDB
    unique_countries_list = pd.Series(countries).unique().tolist()
    flags_df = fetchers.get_flag_image_from_CSDB(unique_countries_list)

    # Assert the lengths of the values, countries and comp_names are equal
    assert len(values) == len(countries) == len(comp_names)
    if return_buffer and save_path is not None:
        raise ValueError("Can't return buffer and save to path at the same time.")

    # Make backend consistent across platforms
    old_backend = mpl.rcParams["backend"]
    mpl.use("agg")

    # Set up the figure with the given height, and font properties
    width = __GR__ * height
    noto = fm.FontProperties(fname=fm.FontManager().findfont(prop="Noto Sans"), size=12 * height / 5)

    # Set the height of the figure and the ratio of the two subplots
    ratio = np.array([0.9, 0.1], dtype=float) * height
    if len(values) > 11:
        height *= len(values) / 11  # increase height of figure
        ratio[0] = height - ratio[1]  # but keep bar at bottom the original size

    # Function to offset the image
    def offset_image(coord, name, ax, h):
        """Offset the image of the flag"""
        img = get_flag(name, flags_df)[8:-8, :, :]
        zoom = res_increase * mpl.rcParams["figure.dpi"] / (3 * 2 * 14)
        im = OffsetImage(img, zoom=zoom, dpi_cor=False)
        im.image.axes = ax
        ab = AnnotationBbox(
            im, (0, coord), xybox=(-30, 0), frameon=True, xycoords="data", boxcoords="offset points", pad=0
        )
        ax.add_artist(ab)

    # Create the figure and the subplots
    fig, ax = plt.subplots(
        2,
        1,
        figsize=(width, height),
        dpi=mpl.rcParams["figure.dpi"] * res_increase,
        gridspec_kw={"height_ratios": ratio},
        sharex=True,
    )
    plt.tight_layout()

    # Remove the spines and margins of the subplots
    for i in range(2):
        ax[i].spines["top"].set_visible(False)
        ax[i].spines["right"].set_visible(False)
        ax[i].spines["bottom"].set_visible(False)
        ax[i].spines["left"].set_visible(False)
        ax[i].margins(x=0, y=0)

    # Set the x-axis limits and ticks
    ind = np.arange(len(values))

    h = 0.5 * len(values) / height * ratio.sum() / ratio[0]  # frac of inches, equal to 2times text size
    _ = ax[0].grid("--", linewidth=0.2, alpha=0.5)
    _ = ax[0].barh(ind, values, height=h, color=["#73ae4c"], alpha=0.5, align="center", label="beta")
    _ = ax[0].set_yticks(ind)

    for i, (c, name) in enumerate(zip(countries, comp_names)):
        offset_image(i, c, ax[0], h)
        _ = ax[0].text(
            0, i, name, verticalalignment="center_baseline", color="White", fontproperties=noto, weight="bold"
        )

    _ = ax[0].set_yticklabels([format_str.format(x) for x in values])
    _ = ax[0].tick_params(axis="y", which="major", pad=52)

    for tick in ax[0].get_yticklabels():
        tick.set_fontproperties(noto)

    # Create the boxplot
    sns.boxplot(x=values, ax=ax[1], showmeans=True, color="#f8ac50")

    _ = ax[0].tick_params(bottom=False, left=False)
    _ = ax[1].tick_params(bottom=False, left=False)
    _ = ax[1].get_xaxis().set_major_formatter(mtick.FuncFormatter(lambda x, p: format_str.format(x)))
    for tick in ax[1].get_xticklabels():
        tick.set_fontproperties(noto)
    _ = ax[1].text(np.mean(values), 0, format_str.format(np.mean(values)), color="Black", fontproperties=noto)

    if save_path:
        plt.savefig(save_path, bbox_inches="tight", dpi=fig.dpi)
        mpl.use(old_backend)
    elif return_buffer:
        buf = io.BytesIO()
        plt.savefig(buf, bbox_inches="tight", dpi=fig.dpi, format="png")
        buf.seek(0)
        plt.close()
        mpl.use(old_backend)
        return buf

    plt.close()


###############################################################################
# Plot Stat DF
###############################################################################


def plot_stat_df(
    stat_df,
    prices_df,
    leverage: float = 0,
    tax_rate: float = 0,
    statistic: Literal["vol", "beta"] = "vol",
    outliers_removal: str = "3 Std Dev Outliers",
    height: int = 800,
    width: int = 1200,
    return_buffer: bool = True,
    show_fig: bool = False,
    return_fig: bool = False
):
    """
    Plot the stat_df and prices_df
    Args:
        stat_df (pd.DataFrame): The dataframe with the statistics
        prices_df (pd.DataFrame): The dataframe with the prices
        statistic (str): The statistic to plot
        outliers_removal (str): The outliers removal method
        leverage (float): The leverage of the company
        tax_rate (float): The tax rate of the company
        return_buffer (bool): Whether to return the buffer
        height (int): The height of the plot
        show_fig (bool): Whether to show the plot

    Returns:
        buffer (BytesIO): The buffer of the plot
    """

    Colors = pd.DataFrame(
        index=["regular", "alpha"],
        data={
            "Daily": ["#00a5cb", "#55c2e4"],
            "Weekly": ["#73ae4c", "#a8cb63"],
            "Monthly": ["#e18c4b", "#f8ac50"],
        },
    )
    stat_name = "Volatility" if statistic == "vol" else "Beta"
    filter_title = "No outlier removal" if outliers_removal == "No Outliers" else outliers_removal + " removed"

    # Create figure with secondary y-axis
    fig = make_subplots(
        rows=2,
        cols=1,
        subplot_titles=(
            "Cumulative Returns Over Time",
            f"Historical {stat_name} by Period and Frequency · {filter_title}",
        ),
        vertical_spacing=0.2,
        row_heights=[0.5, 0.5],  # Adjust the height ratio between the two plots
    )

    # First subplot - Line plot for prices
    fig.add_trace(
        go.Scatter(
            x=prices_df.index,
            y=prices_df["Price"] / prices_df["Price"].iloc[0] - 1,
            mode="lines",
            name="Stock Returns",
            line=dict(color="#c968a6"),
        ),
        row=1,
        col=1,
    )

    # Add market line if it exists
    if "Market" in prices_df.columns:
        fig.add_trace(
            go.Scatter(
                x=prices_df.index,
                y=prices_df["Market"] / prices_df["Market"].iloc[0] - 1,
                mode="lines",
                name="Market Index Returns",
                line=dict(color="#3ba18f"),
            ),
            row=1,
            col=1,
        )

    # Second subplot - Bar plot for volatility
    df_plot = stat_df[outliers_removal].reset_index()
    for i, frequency in enumerate(df_plot["Frequency"].unique()):
        freq_data = df_plot.loc[df_plot["Frequency"] == frequency]
        if statistic == "vol":
            unlev_data = bv.unlever_vol(freq_data[outliers_removal].values, leverage)
        else:
            unlev_data = bv.unlever_beta(freq_data[outliers_removal].values, leverage, tax_rate)
        
        # Add the first floor of the bar plot - the unlevered data
        fig.add_trace(
            go.Bar(
                name=f"{frequency} Levered",
                x=freq_data["Period"],
                y=freq_data[outliers_removal].values,
                text=(
                    [f"{x:.1%}" for x in freq_data[outliers_removal].values]
                    if statistic == "vol"
                    else [f"{x:.2f}" for x in freq_data[outliers_removal].values]
                ),
                textposition="auto",
                textfont=dict(color="white"),
                marker_color=Colors.loc["alpha", frequency],
                hovertemplate=(
                    "%{x}, %{fullData.name}: %{y:.2%}<extra></extra>"
                    if statistic == "vol"
                    else " %{x}, %{fullData.name}: %{y:.2f}"
                ),
                hoverlabel=dict(font=dict(color="white"), bgcolor=Colors.loc["alpha", frequency]),
            ),
            row=2,
            col=1,
        )

        fig.add_trace(
            go.Bar(
                name=f"{frequency} Unlevered",
                x=freq_data["Period"],
                y=unlev_data,
                text=(
                    [f"{x:.1%}" for x in unlev_data]
                    if statistic == "vol"
                    else [f"{x:.2f}" for x in unlev_data]
                ),
                textposition="auto",
                textfont=dict(color="white"),
                marker_color=Colors.loc["regular", frequency],
                hovertemplate=(
                    "%{x}, %{fullData.name}: %{y:.2%}<extra></extra>"
                    if statistic == "vol"
                    else " %{x}, %{fullData.name}: %{y:.2f}"
                ),
                hoverlabel=dict(font=dict(color="white"), bgcolor=Colors.loc["regular", frequency]),
            ),
            row=2,
            col=1,
        )
    
    # Update layout
    fig.update_layout(
        height=height,  # Increase height to accommodate both plots
        width=width,
        showlegend=True,
        barmode="group",
        yaxis=dict(title="Returns", tickformat=".1%"),  # Add dollar sign to price values
        yaxis2=dict(
            tickformat=(
                ".1%" if statistic == "vol" else ".2f"
            ),  # Format y-axis as percentage for volatility or decimal for beta
        ),
    )

    # Update x-axis labels
    fig.update_xaxes(title_text="Date", row=1, col=1)
    fig.update_xaxes(title_text="Period", row=2, col=1)

    # Update y-axis labels
    fig.update_yaxes(title_text="Returns", row=1, col=1)
    fig.update_yaxes(title_text=f"{stat_name}", row=2, col=1)

    if show_fig:
        # Show the plot
        fig.show()

    if return_buffer:
        # Create a buffer image
        buffer = BytesIO()
        fig.write_image(buffer, format="png")
        buffer.seek(0)
        return buffer
    
    elif return_fig:
        return fig


########################################################################
# Multiple Claims vs Firm Value Chart
########################################################################

def multiple_claims_vs_firmvalue(CAP: pd.DataFrame,
                                 firm_value: np.ndarray,
                                 claim_values: pd.Series,
                                 save_dir: Union[str, bytes, os.PathLike],
                                 height: float=20,
                                 res_increase: float=5):
    """Create multiple figures, in each figure 6 charts, each chart of a single claim and ordinary shares unit price
    vs the firm value. The figures are saved to multiple files in save_dir.

    Args:
        CAP (pd.DataFrame): CAP table, has claims for index and 'Q' column.
        firm_value (np.ndarray): point of firm value checked.
        claim_values (pd.DataFrame): the claim values, claims as index, and columns corresponding to firm_value series.
        save_dir (Union[str, bytes, os.PathLike]): directory to save in.
        height (float, optional): height of the figure. Defaults to 20.
        res_increase (float, optional): resolution increase. Defaults to 5.
    """
    charts_in_fig = 6
    width = __GR__ * height / 3

    remain_claims = CAP.shape[0]
    firm_value = firm_value.copy()
    fully_diluted = firm_value / CAP['Q'].sum()
    firm_value = firm_value / 1e6  # in millions
    save_dir = Path(save_dir)

    fig, axs = plt.subplots(charts_in_fig // 2, 2,
                            figsize=(width, height),
                            dpi=mpl.rcParams["figure.dpi"]*res_increase,
                            sharex=False)

    i = 0
    j = 1
    os_per_unit = claim_values.loc['Ordinary shares']  / CAP.loc['Ordinary shares', 'Q']
    for claim in CAP.index:
        claim_per_unit = claim_values.loc[claim]  / CAP.loc[claim, 'Q']

        ax = axs[i // 2, i % 2]
        ax.plot(firm_value, claim_per_unit, lw=3, color='#bd4649')
    #     ax.plot(firm_value, fully_diluted, linestyle='dashed', color='black')
        ax.plot(firm_value, os_per_unit, linestyle='dashed', color='black', label='Price per ordinary share')
        ax.fill_between(firm_value, claim_per_unit, os_per_unit, facecolor='grey', alpha=0.1)

        ax.set_title(f'{claim} unit price Vs. firm value')
        ax.set_xlabel('Firm value at exit (millions)')
        ax.set_xlim(0., firm_value.max())
        ax.set_ylim(0., fully_diluted.max())
        ax.legend(frameon=False)
        ax.grid(alpha=0.5, linestyle='dashed', linewidth=0.5)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
    #     ax.spines['bottom'].set_visible(False)
    #     ax.spines['left'].set_visible(False)
        ax.tick_params(which='major', length=0)
        i += 1

        if i == 6:
            i = 0
            _ = plt.savefig(save_dir / f'claims_to_v_{j}.png', bbox_inches="tight", dpi=fig.dpi)
            j += 1
            remain_claims -= 6
            if remain_claims:
                fig, axs = plt.subplots(charts_in_fig // 2, 2,
                                        figsize=(width, height),
                                        dpi=mpl.rcParams["figure.dpi"]*res_increase,
                                        sharex=False)

    if i != 0:
        # Middle of image - clean remaining
        for i in range(i, charts_in_fig):
            ax = axs[i // 2, i % 2].axis('off')
        _ = plt.savefig(save_dir / f'claims_to_v_{j}.png', bbox_inches="tight", dpi=fig.dpi)
