# ClearStructure Valuation Assistant

- [User guide](Documentation/User_Guide.md)
- [Developer guide](Documentation/Developer_Guide.md)

ClearStructure’s internal desktop app supports the research and peer analysis that feed a valuation. Analysts can build a company profile, research its market, and estimate historical beta and volatility from selected public peers. Home and the sidebar give direct access to all three tools. Research and comps pages support English and Hebrew.

## Analyst workflow

| Stage | What the analyst does | What the app produces |
| --- | --- | --- |
| **Company Search** | Enter a company name and choose a language, or open a saved company profile. | A profile covering incorporation, workforce, products and services, business models, target markets, competition, transactions, and controversies. Results include source links, a raw JSON view, and JSON and HTML exports. |
| **Market Search** | Enter a target market or import a company profile JSON. The importer treats the first product or service in the profile as the main offering and uses its description and target market to frame the query. | Research on market size, historical and projected growth, key players, trends, regulation, and the overall market environment. Suggested public peers come with tickers, exchanges, and reasons for inclusion. Results can be exported as JSON or HTML. |
| **Comps Analysis** | Set engagement details in the top bar and upload a structured Excel workbook, or upload a saved comps analysis JSON. | Historical beta and annualized volatility, peer leverage data, summary tables, comparison charts, and individual company views. Analysts can include or exclude peers and adjust the lookback, sampling frequency, outlier handling, and unlevering. Save the analysis as JSON or export the selected statistic to a formatted Excel report. |

The company profile JSON is the handoff between the two research pages. The analyst reviews Market Search suggestions and manually enters the selected tickers in Comps Analysis or supplies them through the Excel workflow. The market research JSON and saved comps analysis JSON use different formats.

## Data sources and dependencies

| Resource | How the app uses it |
| --- | --- |
| **Gemini and Google Search** | Both desktop research pages use the Google Gen AI SDK with the configured model `gemini-2.5-pro` and Google Search grounding. They require internet access and a `GEMINI_API_KEY`. The service normalizes model-generated JSON and source links, some of which open a Google search for the cited material. |
| **Yahoo Finance** | The online comps mode uses `yfinance` for company information, financial statements, and up to five years of stock and benchmark price history ending at the valuation date. The implementation uses a small fixed exchange-to-benchmark mapping and a limited country lookup, so ticker coverage can be narrower than Yahoo Finance’s. |
| **Local files and assets** | Excel and saved comps JSON support local analysis. Excel import expects a `Historical_prices` sheet with peer metadata, prices, dates, and benchmark data in a specific layout. The bundled `resources/example_output_files/comps_analysis.xlsx` illustrates a report export. Country flags and ClearStructure branding are bundled for charts and reports. |
| **CSDB helpers** | The comps path uses a mocked tax-rate table. Those values are placeholders and can affect unlevered beta. Other library helpers are written to query CSDB for data such as yield curves, FX rates, and risk premiums. |
| **Desktop and analytics stack** | Python and PySide6 provide the desktop UI, with background workers for research and the initial comps run. CSCORE uses pandas, NumPy, SciPy, and statsmodels for data and statistics, Matplotlib and related libraries for charts, and openpyxl for formatted Excel exports. The fuller dependency list is in [requirements.txt](requirements.txt). |

## Repository map

| Path | Role |
| --- | --- |
| [main.py](main.py) and [ui/](ui/) | Desktop entry point, navigation, and analyst-facing pages. |
| [services/gemini_service.py](services/gemini_service.py) and [definitions/market_search.md](definitions/market_search.md) | The Python service contains the prompts and normalization used at runtime. The Markdown file describes the intended market research behavior. |
| [CSCORE/](CSCORE/) | Reusable comps, beta and volatility estimation, charting, and report code. Also contains option pricing, numerical simulation, curves, and capital-structure models outside the desktop workflow. |
| [web_app/](web_app/) | Separate React, TypeScript, and Vite company-search app from AI Studio. It has English and Hebrew views, JSON download, and printable HTML. Vite injects the Gemini key into browser-side code. |
| [old_app_logic/](old_app_logic/) | Legacy Streamlit comps implementation. |
| [project.toml](project.toml) | Desktop project metadata, including the declared Python 3.13+ target. |

The current desktop screens cover research and peer statistics. Although the Comps screen mentions multiples, its implemented statistic selector and report exports cover beta and volatility.
