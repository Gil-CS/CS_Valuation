#######################################################################
# Imports
#######################################################################

import streamlit as st
import pandas as pd
import numpy as np
from typing import List, Dict, Literal
from io import BytesIO

from CSCORE.Comps.comps import CompsAnalysis, Company, CompsStatistic

########################################################################
# Function - company_tab
########################################################################

def company_tab(company: Company):
    """
    Display the company tab in the app.

    Args:
        company (Company): The company object.
    """

    # Initialize the session state
    st.session_state[company.Symbol] = company

    # Set the title
    st.title(f"{company.Name} - {company.Symbol}")

    # Write the description and website
    st.write("**Description:** ", company.Description)
    st.write("**Website:** ", company.Website)

    # Create the columns
    col1, col2, col3, col4, col5, col6 = st.columns(6)

    # Write the industry, tax rate, exchange, country, currency, and leverage
    with col1:
        st.write("**Industry:** ", company.Industry)
    with col2:
        st.write("**Tax Rate:** ", f"{company.Tax_rate:.2f}%")
    with col3:
        st.write("**Exchange:** ", company.Exchange)
    with col4:
        st.write("**Country:** ", company.Country)
    with col5:
        st.write("**Currency:** ", company.Currency)
    with col6:
        st.write("**Leverage:** ", f"{company.Leverage:.2f}")

    # Create a divider
    st.divider()

    # Create the columns for the balance sheet, income statement, and historical volatility or beta
    col1, col2 = st.columns(2)

    # Write the balance sheet
    with col1:
        st.subheader("Balance Sheet")
        st.dataframe(company.Balance_sheet, use_container_width=True, hide_index=False)

    # Write the income statement
    with col2:
        st.subheader("Income Statement")
        st.dataframe(company.Income_statement, use_container_width=True, hide_index=False)

    # Create a divider
    st.divider()

    # Write the plot
    if st.session_state.statistic == "vol":
        st.plotly_chart(
            company.Historical_volatility.plot_stat_df(
                return_buffer=False,
                return_fig=True,
                show_fig=False,
                outliers_removal=st.session_state["outliers_key_vol"],
            ),
            use_container_width=True,
        )
    elif st.session_state.statistic == "beta":
        st.plotly_chart(
            company.Historical_beta.plot_stat_df(
                return_buffer=False,
                return_fig=True,
                show_fig=False,
                outliers_removal=st.session_state["outliers_key_beta"],
            ),
            use_container_width=True,
        )

################################################################################
# Function - get_file
################################################################################

def get_file():
    """Get the file from the file uploader."""
    file = st.sidebar.file_uploader("Upload a Excel file", key="file_uploader", on_change=initialize_comps)
    if file:
        st.session_state["file"] = True
    return file

########################################################################
# Function - initialize_comps_from_yahoo
########################################################################

def initialize_comps_from_yahoo():
    """Initialize the comps analysis object from Yahoo Finance."""
    st.session_state["file"] = True
    st.session_state["tickers_list"] = st.session_state.tickers.split(" ")
    comps_analysis_object = CompsAnalysis(
        main_company=st.session_state.main_company,
        symbol=st.session_state.symbol,
        tickers_list=st.session_state["tickers_list"],
        from_yahoo=True,
        analysis_date=st.session_state.valuation_date,
    )
    st.session_state["CompsAnalysis"] = comps_analysis_object
    st.session_state["CompsList"] = comps_analysis_object.Comps_list

#######################################################################
# Function - insert_tickers
#######################################################################

def insert_tickers():
    """Insert tickers into the comps analysis object."""
    tickers = st.text_input("Enter Tickers (space separated)", key="tickers", on_change=initialize_comps_from_yahoo)
    return tickers

#######################################################################
# Function - export_to_excel
#######################################################################

def export_to_excel():
    """Export the comps analysis to an Excel file."""
    with st.expander("Export to Excel"):
        # Get the workbook
        comps_analysis_object = st.session_state.CompsAnalysis
        if st.session_state.statistic == "vol":
            workbook = comps_analysis_object.Comps_volatility.to_excel(return_workbook=True, save_to_file=False)
        elif st.session_state.statistic == "beta":
            workbook = comps_analysis_object.Comps_beta.to_excel(return_workbook=True, save_to_file=False)

        # Convert workbook to bytes
        excel_file = BytesIO()
        workbook.save(excel_file)
        excel_file.seek(0)

        # Download the Excel file
        st.download_button(
            label="Download Excel file",
            data=excel_file.getvalue(),
            file_name=f"{comps_analysis_object.Main_company}_{comps_analysis_object.Analysis_date.strftime('%Y-%m-%d')}_comps_analysis.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

#######################################################################
# Function - analyze_comps
#######################################################################

def initialize_comps():
    """Cache the comps analysis object. The underscore prefix tells Streamlit not to hash the file object."""

    file = st.session_state["file_uploader"]

    if not file:
        return

    # Create a BytesIO object from the uploaded file
    file_bytes = BytesIO(file.getvalue())

    # Initialize the comps analysis object
    comps_analysis_object = CompsAnalysis(
        main_company=st.session_state.main_company,
        symbol=st.session_state.symbol,
        comps_file=file_bytes,
        comps_sheet="Historical_prices",
        analysis_date=st.session_state.valuation_date,
    )

    # Cache the comps analysis object
    st.session_state.CompsAnalysis = comps_analysis_object
    st.session_state.CompsList = comps_analysis_object.Comps_list

#######################################################################
# Function - update_parameters
#######################################################################

def update_parameters(
    object: CompsAnalysis,
    statistic: str,
    symbol: str,
    outliers: int,
    period: int,
    frequency: str,
    unlevered: bool,
    drop_outliers_until_convergence: bool,
    main_company: str,
):
    """Update the parameters of the comps analysis object.

    Args:
        object (CompsAnalysis): The comps analysis object.
        statistic (str): The statistic to update.
        symbol (str): The symbol of the company.
        outliers (int): The number of outliers.
        period (int): The period.
        frequency (str): The frequency.
        unlevered (bool): Whether to unlever the comps.
        drop_outliers_until_convergence (bool): Whether to drop outliers until convergence.
        main_company (str): The main company.
    """
    object.Symbol = symbol
    object.Outliers[statistic] = outliers
    object.Period[statistic] = period
    object.Frequency[statistic] = frequency
    object.Unlevered[statistic] = unlevered
    object.Drop_outliers_until_convergence[statistic] = drop_outliers_until_convergence
    object.Main_company = main_company

    # Update the comps volatility object
    if statistic == "vol":
        object.Comps_volatility.Outliers = outliers
        object.Comps_volatility.Period = period
        object.Comps_volatility.Frequency = frequency
        object.Comps_volatility.Unlevered = unlevered
        object.Comps_volatility.Drop_outliers_until_convergence = drop_outliers_until_convergence
        object.Comps_volatility.Main_company = main_company

    elif statistic == "beta":
        object.Comps_beta.Outliers = outliers
        object.Comps_beta.Period = period
        object.Comps_beta.Frequency = frequency
        object.Comps_beta.Unlevered = unlevered
        object.Comps_beta.Drop_outliers_until_convergence = drop_outliers_until_convergence
        object.Comps_beta.Main_company = main_company

#######################################################################
# Function - update_statistic_object
#######################################################################

def update_statistic_object():
    """Update the statistic object.

    This function updates the statistic object based on the selected statistic.
    It updates the comperable companies in the comps analysis object.
    """

    if st.session_state.statistic == "vol":
        # get the edited rows
        dct = st.session_state.meta_df_key_vol
        # get the edited ilocs
        edited_ilocs = list(dct["edited_rows"].keys())
        # get the edited comperable
        edited_comperable = [dct["edited_rows"][i]["Comperable"] for i in edited_ilocs]
        # update the comperable companies
        st.session_state.CompsAnalysis.Comps_volatility.update_comperable_comp(
            ilocs=edited_ilocs, comperable=edited_comperable
        )

    elif st.session_state.statistic == "beta":
        # get the edited rows
        dct = st.session_state.meta_df_key_beta
        # get the edited ilocs
        edited_ilocs = list(dct["edited_rows"].keys())
        # get the edited comperable
        edited_comperable = [dct["edited_rows"][i]["Comperable"] for i in edited_ilocs]
        # update the comperable companies
        st.session_state.CompsAnalysis.Comps_beta.update_comperable_comp(
            ilocs=edited_ilocs, comperable=edited_comperable
        )

#######################################################################
# Function - present_results
#######################################################################

def present_results():
    """Present the results of the comps analysis.

    This function updates the comps analysis object and presents the results.
    """

    # Update the comps analysis
    comps_analysis_object = st.session_state.CompsAnalysis

    # Update the parameters
    update_parameters(
        object=comps_analysis_object,
        statistic=st.session_state.statistic,
        symbol=st.session_state.symbol,
        outliers=st.session_state[f"outliers_key_{st.session_state.statistic}"],
        period=st.session_state[f"period_key_{st.session_state.statistic}"],
        frequency=st.session_state[f"frequency_key_{st.session_state.statistic}"],
        unlevered=st.session_state[f"unlevered_key_{st.session_state.statistic}"],
        drop_outliers_until_convergence=st.session_state[
            f"drop_outliers_until_convergence_key_{st.session_state.statistic}"
        ],
        main_company=st.session_state.main_company,
    )
    st.session_state.CompsAnalysis = comps_analysis_object

    # Update the statistic object
    if st.session_state.statistic == "vol":
        # get the statistic dataframe
        comps_analysis_object.Comps_volatility.Stat_df = comps_analysis_object.Comps_volatility.get_comps_stat_df()
        # get the analysis dataframe
        comps_analysis_object.Comps_volatility.Analysis_df = comps_analysis_object.Comps_volatility.get_analysis_df()
        # get the summary table
        comps_analysis_object.Comps_volatility.Summary_df = comps_analysis_object.Comps_volatility.get_summary_table()
        # get the statistic object
        statistic_object = comps_analysis_object.Comps_volatility
        # present the statistic object
        meta_df_vol = st.data_editor(
            pd.concat([statistic_object.Meta_df, statistic_object.Stat_df], axis=1),
            hide_index=isinstance(statistic_object.Meta_df.index, pd.RangeIndex),
            use_container_width=True,
            column_config={"Comperable": st.column_config.CheckboxColumn(default=True, required=True)},
            key=f"meta_df_key_vol",
            on_change=update_statistic_object,
        )

    elif st.session_state.statistic == "beta":
        # get the statistic dataframe
        comps_analysis_object.Comps_beta.Stat_df = comps_analysis_object.Comps_beta.get_comps_stat_df()
        # get the analysis dataframe
        comps_analysis_object.Comps_beta.Analysis_df = comps_analysis_object.Comps_beta.get_analysis_df()
        # get the summary table
        comps_analysis_object.Comps_beta.Summary_df = comps_analysis_object.Comps_beta.get_summary_table()
        # get the statistic object
        statistic_object = comps_analysis_object.Comps_beta
        # Present the results
        meta_df_beta = st.data_editor(
            pd.concat([statistic_object.Meta_df, statistic_object.Stat_df], axis=1),
            hide_index=isinstance(statistic_object.Meta_df.index, pd.RangeIndex),
            use_container_width=True,
            column_config={"Comperable": st.column_config.CheckboxColumn(default=True, required=True)},
            key=f"meta_df_key_beta",
            on_change=update_statistic_object,
        )

    # Present the results
    col1, col2 = st.columns([1, 2])

    # Present the summary table and analysis table
    with col1:
        st.dataframe(statistic_object.Summary_df, hide_index=False, use_container_width=True)
        st.dataframe(statistic_object.Analysis_df, hide_index=False, use_container_width=True)

    # Present the plot
    with col2:
        if st.session_state.statistic == "vol":
            st.image(statistic_object.plot_flag_comps_chart(return_buffer=True, res_increase=0.7, height=8))
        elif st.session_state.statistic == "beta":
            st.image(statistic_object.plot_flag_comps_chart(return_buffer=True, res_increase=0.7, height=8))

#######################################################################
# Function - get_comps_parameters
#######################################################################

def get_comps_parameters():
    """Get the comps parameters.

    This function gets the comps parameters from the user.
    """
    comps_analysis_object: CompsAnalysis = st.session_state.CompsAnalysis

    # Get the statistic
    statistic = st.selectbox("Select Statistic To Analyze", ["vol", "beta"], key="statistic")

    # Get the columns
    col1, col2, col3, col4, col5 = st.columns(5)

    # Get the number of outliers
    with col1:
        st.write("Number of Outliers")
        if statistic == "vol":
            outliers_vol = st.selectbox(
                "Outliers",
                key=f"outliers_key_vol",
                options=[
                    "3 Std Dev Outliers",
                    "2.5 Std Dev Outliers",
                    "2 Std Dev Outliers",
                    "1.5 Std Dev Outliers",
                    "No Outliers",
                ],
            )
        elif statistic == "beta":
            outliers_beta = st.selectbox(
                "Outliers",
                key=f"outliers_key_beta",
                options=[
                    "3 Std Dev Outliers",
                    "2.5 Std Dev Outliers",
                    "2 Std Dev Outliers",
                    "1.5 Std Dev Outliers",
                    "No Outliers",
                ],
            )

    # Get the period
    with col2:
        st.write("Period")
        if statistic == "vol":
            period_vol = st.selectbox(
                "Period", key=f"period_key_vol", options=["1 Years", "2 Years", "3 Years", "4 Years", "5 Years"]
            )
        elif statistic == "beta":
            period_beta = st.selectbox(
                "Period", key=f"period_key_beta", options=["1 Years", "2 Years", "3 Years", "4 Years", "5 Years"]
            )

    # Get the frequency
    with col3:
        st.write("Frequency")
        if statistic == "vol":
            frequency_vol = st.selectbox("Frequency", options=["Daily", "Weekly", "Monthly"], key=f"frequency_key_vol")
        elif statistic == "beta":
            frequency_beta = st.selectbox(
                "Frequency", options=["Daily", "Weekly", "Monthly"], key=f"frequency_key_beta"
            )

    # Set the drop outliers until convergence
    with col4:
        st.write("Drop Outliers Until Convergence")
        if statistic == "vol":
            drop_outliers_until_convergence_vol = st.checkbox(
                "Drop Outliers Until Convergence",
                key=f"drop_outliers_until_convergence_key_vol",
                value=comps_analysis_object.Drop_outliers_until_convergence["vol"],
            )
        elif statistic == "beta":
            drop_outliers_until_convergence_beta = st.checkbox(
                "Drop Outliers Until Convergence",
                key=f"drop_outliers_until_convergence_key_beta",
                value=comps_analysis_object.Drop_outliers_until_convergence["beta"],
            )

    # Set the unlevered
    with col5:
        st.write("Unlevered")
        if statistic == "vol":
            unlevered_vol = st.checkbox(
                "Unlevered", key=f"unlevered_key_vol", value=comps_analysis_object.Unlevered["vol"]
            )
        elif statistic == "beta":
            unlevered_beta = st.checkbox(
                "Unlevered", key=f"unlevered_key_beta", value=comps_analysis_object.Unlevered["beta"]
            )