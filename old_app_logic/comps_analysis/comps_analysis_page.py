import streamlit as st
import pandas as pd
import CSAI.comps_analysis.comps_analysis_logic as logic
from io import BytesIO

# Set the title
st.title("Comps Statistics")

# Initialize the session state
st.session_state["CompsAnalysis"] = st.session_state.get("CompsAnalysis", None)
st.session_state["file"] = st.session_state.get("file", False)
st.session_state["CompsList"] = st.session_state.get("CompsList", [])
st.session_state["tab_contents"] = st.session_state.get("tab_contents", {})
comps_analysis_object = st.session_state["CompsAnalysis"]


# Initialize the sidebar
with st.sidebar:
    st.title("Comps Statistics")
    st.write("This app is used to analyze the comps of a company.")
    st.write("It is a work in progress and will be updated soon.")
    st.write("Please contact me at [email](mailto:joseph@josephroque.com) for any questions or feedback.")

    st.write("Valuation Date")
    valuation_date = st.date_input("Valuation Date", key="valuation_date", value="today" if not comps_analysis_object else comps_analysis_object.Analysis_date)

    st.write("Company")
    maincompany = st.text_input("Company", key="main_company", value="None" if not comps_analysis_object else comps_analysis_object.Main_company)

    st.write("Symbol")
    symbol = st.text_input("Symbol", key="symbol", value="None" if not comps_analysis_object else comps_analysis_object.Symbol)

    # set file uploader
    file = logic.get_file()
    tickers = logic.insert_tickers()

if st.session_state["file"]:
    comps_analysis_object = st.session_state["CompsAnalysis"]

    if st.session_state["CompsList"]:
        
        tabs = st.tabs(["Comps Analysis"] + [company.Symbol for company in st.session_state["CompsList"]])

        # Handle each tab
        for i, tab in enumerate(tabs):
            with tab:
                tab_key = f"tab_{i}"
                if i == 0:
                    logic.get_comps_parameters()
                    logic.present_results()
                    logic.export_to_excel()
                else:
                    logic.company_tab(st.session_state.CompsAnalysis.Comps_list[i-1])