# ClearStructure Valuation Assistant Developer Guide

## Local development

From the repository root, use Python 3.13 or later as declared in [project.toml](../project.toml). On Windows, create a virtual environment, install the dependencies from [requirements.txt](../requirements.txt), and launch the desktop entry point.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

For live research, set `GEMINI_API_KEY` in your environment or root `.env` file. Yahoo Finance mode also requires internet access and uses the `yfinance` integration. The browser app has its own [setup instructions](../web_app/README.md) and `.env.local`.

## Architecture

| Location | Responsibility |
| --- | --- |
| [main.py](../main.py) and [ui/](../ui/) | PySide6 bootstrap, global styling, stacked pages, localization, file dialogs, output rendering, and worker threads. |
| [services/gemini_service.py](../services/gemini_service.py) | Lazy Gemini client, separate company and market prompts, JSON parsing, and normalization into UI data structures. |
| [CSCORE/Comps/comps.py](../CSCORE/Comps/comps.py) | Input adapters, per-company models, historical statistic grids, peer selection, summary tables, and serialization. |
| [CSCORE/Estimations/beta_vol.py](../CSCORE/Estimations/beta_vol.py) | Date and return preparation, beta and volatility estimation, outlier handling, and leverage adjustments. |
| [CSCORE/Charts/](../CSCORE/Charts/) and [CSCORE/Outputs/](../CSCORE/Outputs/) | Chart rendering and formatted workbook output. |
| [CSCORE/Data/](../CSCORE/Data/) and [resources/](../resources/) | Data adapters and local assets, including country flags, branding, and a sample output workbook. |
| [web_app/](../web_app/) and [old_app_logic/](../old_app_logic/) | Separate React/Vite company research app and legacy Streamlit comps code, respectively. The desktop launcher imports its own PySide6 pages. |

## Workflow and control flow

### Desktop startup

`main()` loads dotenv, constructs a `QApplication`, applies `GLOBAL_STYLESHEET`, and starts the event loop. `MainWindow` creates `HomePage`, `SearchPage`, `MarketSearchPage`, and `CompsAnalysisPage` in a `QStackedWidget`. The sidebar and the three Home launch signals drive navigation.

### Company and market research

1. `SearchPage.start_analysis()` launches `AnalysisWorker`, which calls `analyze_company()`. `MarketSearchPage.start_analysis()` launches `MarketAnalysisWorker`, which calls `analyze_market()`.
2. Both service functions call Gemini with Google Search grounding. They extract the JSON object from the response text, parse it, and normalize it. Worker signals deliver either the normalized dictionary or an error message to the page.
3. The page renders the result as sections and source-linked cards, including the shared `DataCardWidget`. Both pages can show raw JSON or export JSON, HTML, and PDF. Company Search also renders previously saved profiles.
4. `MarketSearchPage.upload_json_file()` displays a saved market report immediately or builds a new query from the company name and first entry in `products_and_services`. The stored company context takes precedence over the query box until cleared. Market JSON exports store the report title, and imports use the filename as a fallback for older exports.

The runtime research prompts and schemas live in the Python service. [definitions/market_search.md](../definitions/market_search.md) describes the desired market research behavior. Sync both when requirements change. The peer screen is specified in the prompt, and peer selection remains an analyst handoff to Comps Analysis.

### Comps Analysis

1. Excel uploads are parsed into `CompsDataset` before a run. `CompsAnalysisPage.start_analysis()` validates the selected input and starts `CompsAnalysisWorker`. The worker restores JSON through `CompsAnalysis.from_json()` or analyzes the prepared dataset. The FactSet control is a placeholder for another dataset provider. The Yahoo Finance adapter remains available in CSCORE.
2. `CompsAnalysis` builds `Company` instances with metadata, financials where available, and dated share and benchmark price series. Each company uses `HistoricalStatistic` to calculate historical results. The analysis maintains a `CompsStatistic` for each of beta and volatility.
3. The dashboard uses the active peer estimates for its mean, median, coverage, and native Qt comparison bars. Parameters and inclusion flags feed `recalculate_statistic()`, which refreshes the dashboard on the UI thread. Company detail charts render when their tabs are first opened.
4. JSON saves the reusable dataset and calculation settings. Excel export calls `CompsStatistic.to_excel()` for the currently selected statistic.

## Function and class index

### Desktop and research service

| Symbol | Purpose |
| --- | --- |
| `main()`, `MainWindow.init_ui()`, `switch_page()`, `toggle_sidebar()` | Start Qt, build the application shell, switch pages, and show or hide navigation. |
| `HomePage`, `DataCardWidget`, `ResizableImageLabel` | Provide the home screen, reusable source-linked research cards, and aspect-preserving image resizing. |
| `SearchPage.upload_json_file()` | Read an existing company profile and render it. |
| `MarketSearchPage.upload_json_file()`, `clear_company_context()` | Open saved market research or set and clear the profile-derived market query. |
| `AnalysisWorker.run()`, `MarketAnalysisWorker.run()` | Run company and market requests in background threads and emit results or errors. |
| `render_results()`, `toggle_json_view()`, `save_json_file()`, `save_html_report()`, `save_pdf_report()` on both research pages | Display results, switch to raw data, and export research. |
| [`ui/report_export.py`](../ui/report_export.py) | Paginate the shared HTML report structure for A4 using Qt and write the PDF through an atomic save. |
| `get_client()`, `analyze_company()`, `analyze_market()` | Initialize the configured API client and execute the two grounded research requests. |
| `get_any_key()`, `normalize_source()`, `normalize_extracted_data()` | Accept common key and field variants and normalize content and source pairs. |
| `normalize_analysis()`, `normalize_market_analysis()`, `normalize_comparables()` | Shape company profiles, market reports, and suggested peer rows for consumers. |

### Comps UI and core classes

| Symbol | Purpose |
| --- | --- |
| `CompsAnalysisPage.upload_excel_file()`, `upload_json_file()`, `start_analysis()` | Read the selected file or ticker input and launch the initial run. |
| `CompsAnalysisWorker.run()` | Dispatch Excel or saved JSON input and return a `CompsAnalysis` object. |
| `render_all_tabs()`, `render_comps_tab()`, `render_company_details_tab()` | Build the peer analysis and per-company views. |
| `on_stat_changed()`, `on_param_changed()`, `on_comp_toggled()`, `recalculate_statistic()` | Apply UI selections to the active statistic and refresh its outputs. |
| `save_json_file()`, `save_excel_file()` | Export the analysis snapshot or the current statistic report. |
| `CompsAnalysis.get_comps_from_yahoo()`, `get_comps_data_from_excel()` | Build company inputs from ticker lookups or extract the workbook’s positional data blocks. |
| `CompsAnalysis.get_analysis_df()`, `to_json()`, `from_json()` | Build a configuration table and serialize or reconstruct an analysis. |
| `Company.get_attributes_from_excel_sheet()`, `get_historical_volatility()`, `get_historical_beta()` | Read company-sheet attributes and expose the two per-company estimates. |
| `HistoricalStatistic.time_series()`, `get_historical_stat()`, `plot_historical_price()`, `plot_stat_df()` | Prepare price data, build the historical statistics grid, and render price and statistic charts. |
| `CompsStatistic.get_comps_stat_df()`, `get_analysis_df()`, `get_summary_table()` | Assemble peer estimates, calculation settings, and mean and median outputs. |
| `CompsStatistic.update_comperable_comp()`, `plot_flag_comps_chart()`, `to_excel()` | Change peer inclusion, render the flagged comparison chart, and build the formatted report. |

### Estimation, output, and data helpers

| Symbol | Purpose |
| --- | --- |
| `get_comps_prices_data_indexed_by_date()`, `get_mid_week_days()`, `get_frequency_data()`, `get_returns()` | Align prices to dates, select observations by frequency, and derive returns. |
| `remove_outliers_for_vol()`, `estimate_yearly_vol()`, `get_historical_vol()` | Filter returns and estimate annualized volatility over the selected window. |
| `remove_outliers_for_beta()`, `estimate_beta()`, `get_historical_beta()` | Filter observations and estimate beta from stock and benchmark returns. |
| `unlever_beta()`, `unlever_vol()` | Adjust beta using leverage and tax, and scale volatility by one minus leverage. |
| `charts.flag_comps_chart()`, `time_series_plot()`, `plot_stat_df()` | Render peer comparisons and company statistic visualizations. |
| `excel.write_CS_excel()`, `df_to_ws()`, `add_logo_to_ws_beginning()` | Assemble, populate, and brand openpyxl workbooks. |
| `corporate_tax_rates_as_of()`, `get_flag_image_from_CSDB()`, `get_cs_logo()` | Load annual corporate tax rates from the bundled workbook, resolve local or fallback flags, and load bundled branding. |
| Web `analyzeCompany()` | Run the browser app’s separate Gemini company-search flow with its own prompt and normalizers. |

Other CSCORE entry points include `bsm_call()` and `bsm_put()` for analytical option pricing, `Call_binom()` and `ESOP_binom()` for tree models, `simulate_CIR_model()` and `simulate_Heston_model()` for simulation, `get_rf_curve()` for risk-free curves, and `run_model()` and `calc_cap_structure()` for capital-structure analysis. These are library modules outside the desktop navigation.

## Data contracts and source caveats

| Input or resource | Contract and behavior |
| --- | --- |
| Gemini and Google Search | Desktop model ID is `gemini-2.5-pro` in code. Research content is model-generated and parsed as JSON. Sourced fields generally use `[content, [[source_name, url], ...]]`. Normalization can replace source URLs with Google searches. |
| Company and market JSON | A company profile includes `company_name` and `products_and_services`. Market JSON includes research fields and `eligible_comparable_public_companies`, with peer rows shaped as `[name, ticker, exchange, reason]`. |
| Yahoo Finance | Loads company metadata, quarterly financial statements, and requests five years of close prices for shares and benchmarks with an end date set to the analysis date. Exchange and country lookups are fixed and limited. The Yahoo path populates a field labeled `Net_debt` from Yahoo’s `totalDebt`; leverage uses that value divided by enterprise value. Metadata is taken from Yahoo’s current response. |
| Excel input | The loader reads `Historical_prices`. The first nine columns are peer metadata, with the price, date, and benchmark blocks separated by spacer columns and sized by peer count. Each peer also needs a worksheet whose name matches its ticker. That profile sheet is parsed using fixed column positions. The bundled sample contains an output `Volatility` sheet. |
| Comps JSON and report | JSON keeps the target, date, settings, underlying tables, and company objects serialized as data, including pandas tables in split orientation. Peer inclusion flags are absent from the snapshot. The Excel report contains the selected statistic’s tables and chart. |
| CSDB and local assets | Comps tax rates come from `resources/Comps utils/tax_rate_by_country.xlsx`. Each peer is matched by country, using the most recent populated year at or before the valuation year. Other adapters are written for CSDB yield curves, FX, classifications, comps data, and risk premiums. The desktop comps charts and Excel branding use local assets or their built-in fallbacks. |
| Browser app | React, TypeScript, and Vite. Its service uses the configured `gemini-3-pro-preview` model ID. Vite substitutes the Gemini key into the client bundle, so anyone who can retrieve that bundle can access the key. |

## Maintaining and checking changes

The desktop [Comps Lookup page](../ui/pages/rbic_page.py) uses [CSCORE’s RBIC loader](../CSCORE/Comps/rbic.py) to read the bundled workbook in `resources/RBIC tree`. Each selection is keyed by its RBIC code and ancestor path. Workspace files preserve the selected group.

The workspace format is a versioned `.csw` ZIP archive with `session.json` and optional PNG chart previews. [ui/workspace.py](../ui/workspace.py) captures and restores the engagement, research, and comps pages. The archive stores pending comps data separately from completed results, and completed runs include cached historical statistic grids and separate peer inclusion flags for beta and volatility. The app writes workspace archives atomically and keeps its recovery copy in the OS local application-data folder.

- For research schema changes, check the prompt, normalizers, cards, JSON, HTML, and PDF exports, and the company-to-market handoff. Review the browser implementation separately when it should receive the same change.
- For comps changes, exercise each affected input mode, switch between beta and volatility, change the calculation settings and peer selections, export each statistic, and reopen a saved JSON run.
- Use the [user guide](User_Guide.md) to keep instructions and visible button names aligned with the desktop UI.
