# ClearStructure Valuation Assistant User Guide

Use the desktop app to research a company, understand its market, and estimate beta and volatility from public peers. Each tool is available from the sidebar. You can start at any stage. The research and comps screens support English and Hebrew.

## Company Search

1. Open **Company Search** from the sidebar or click **Open Company Search** on Home.
2. Choose English or Hebrew, enter the company name, and click **Search**. Use the legal name and add identifying context if the name is ambiguous.
3. Review incorporation, headcount, products and services, business models, target markets, transactions, and controversies. Open the source links for figures you plan to use. Some links open a Google search for the cited material.
4. Click **Save JSON to File** to reuse the profile in Market Search or reopen it with **Upload JSON File**. Use **Save PDF Report** for a paginated copy with source links, **Save HTML Report** for a browser copy, or **View Raw JSON** to inspect the data.

## Market Search

1. Open **Market Search** and choose the report language.
2. Enter a market directly, such as “commercial solar installation in Israel,” or select **Open JSON File**. A saved market report opens immediately. A company profile from Company Search supplies context for a new search.
3. Check the **Company Context Active** banner if you imported a profile. The app uses the first listed product or service and its target market. If you want a different offering, select **Clear Context** and enter that market directly.
4. Click **Search Market**. Review the market size, historical and projected growth, key players, trends, and regulatory context. Check the geography, dates, and underlying sources before using an estimate.
5. Review the suggested public peers, including their tickers, exchanges, and reasons for inclusion. Confirm the business fit and reporting history, then enter the peers you select in Comps Analysis. Save the market results as PDF, JSON, or HTML for your records.

## Engagement Details

Use **Engagement Details** in the top bar on any page to set the target company and valuation date. **More details** contains optional fields for the engagement reference, client, analyst, and notes. Setting a target can prefill the Company Search input. A new Excel-based comps run needs a valuation date. Saved comps runs retain the company and date used for that run.

## Save and reopen a workspace

Click **Save Workspace** in the top bar to create a `.csw` file. Use **Open Workspace** to reopen it or switch engagements. The file restores engagement details, research inputs and results, the last page, and comps data, results, settings, and peer selections. Opened company charts can reuse their saved previews.

The app also saves a local recovery copy every two minutes while idle between runs and when the window closes. If a recovery copy exists at launch, choose **Resume Last Workspace** or **Start Fresh**. The next recovery save replaces that copy. Use named workspace files to keep separate engagements.

Excel uploads are parsed as soon as you select them. A workspace can save the prepared data before you click **Run Comps Analysis**, and you can rerun it after reopening without the original workbook.

## Comps Analysis

Use **Comps Lookup** in the sidebar to explore FactSet industry groups before choosing peers. Expand categories in the left-hand tree and select a group at any level to read its full description in the details panel.

After running Comps Analysis, open **Ratios & Multiples** and select a metric, reporting window, and comparison mode. The dashboard gives each included peer one vote, using either its median or its latest reported period. Use the checkboxes to choose peers for this dashboard and **Export Observations CSV** to save the period values and their status. Check that the reporting basis is comparable across peers before using the summary.

To get a suggestion, click **Suggest RBIC Match** in the **Let AI find a matching sector** card. Review the company information carried over from Company Search, or enter your own business description and revenue mix. Click **Suggest Match** to send the reviewed text to Gemini. The result and rationale stay in the card while you browse and are saved with the workspace. Click **Show in Tree** to return to the suggested group.

1. Open **Comps Analysis**. Set the valuation date for a new Excel-based analysis in **Engagement Details**.
2. Choose the source that matches your data.

   | Source | What to provide |
   | --- | --- |
   | **Upload Excel File** | Choose a team-format workbook with a `Historical_prices` sheet and a worksheet named for each peer ticker. The history sheet contains peer metadata, share prices, dates, and benchmark prices. |
   | **Upload Saved Data** | Select a file previously exported with **Save Analysis to JSON**. It supplies the saved target, valuation date, inputs, and settings. |
   | **Get FactSet Data** | Placeholder for a future integration. |

3. Click **Run Comps Analysis**. The **Dashboard** shows the mean, median, number of included peers with an estimate, and the comparison chart. Use the selector to switch between **Volatility** and **Beta**.
4. Open **Calculation settings** to change the lookback, frequency, outlier handling, or leverage adjustment. For new runs, each peer gets the latest available corporate tax rate for its country at or before the valuation year. A peer with leverage and no matching rate has no unlevered beta estimate.
5. Use the checkboxes in the peer table below the chart to control which companies contribute to the selected statistic. Open a company tab to see the profile above the chart and switch between **Balance Sheet** and **Income Statement** in the full-height panel beside it. Peers with insufficient price or benchmark history can have missing results.
6. Click **Download Excel Report** to export the selected statistic. Switch statistics and export again if you need both. Choose different filenames to keep both reports. Use **Save Analysis to JSON** when you want to reopen the dataset and settings. Record the final peer selections in the report or workpapers, since the saved JSON does not store the inclusion checkboxes.

The [sample Excel report](../resources/example_output_files/comps_analysis.xlsx) shows what an export looks like. Use a team-format input workbook to start an Excel-based run.

## Which files to keep

| File | Use |
| --- | --- |
| Company profile JSON | Reopen in Company Search or use as input for Market Search. |
| Market research JSON | Reopen the saved research and peer suggestions in Market Search. |
| Comps analysis JSON | Reopen the comps data and calculation settings. |
| Research HTML | Read or share the company or market report in a browser. |
| Research PDF | Share or print a paginated company or market report with source links. |
| Comps Excel report | Keep the selected statistic, supporting tables, and chart with your valuation workpapers. |

## If a search or analysis fails

- **Company or market search** requires internet access and a configured Gemini API key. Check connectivity and ask your app administrator to confirm the key if the error persists.
- **Excel import** depends on worksheet names and column positions. If peers are missing, check that their ticker values match their worksheet names and that the history blocks follow the team format.
- **JSON import** depends on the file type. Use a company profile for the research screens and a saved comps analysis for Comps Analysis. Local files can be used without a new Gemini or Yahoo Finance request.
