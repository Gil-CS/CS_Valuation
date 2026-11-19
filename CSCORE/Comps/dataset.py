from dataclasses import dataclass
from io import StringIO

import openpyxl
import pandas as pd

from CSCORE.Comps.comps import CompsAnalysis, Company, bv, fetchers


PROFILE_FIELDS = (
    "name", "symbol", "industry", "website", "exchange", "currency",
    "description", "balance_sheet", "income_statement",
)


@dataclass
class CompsDataset:
    metadata: pd.DataFrame
    prices: pd.DataFrame
    dates: pd.DataFrame
    benchmarks: pd.DataFrame
    profiles: list[dict]

    @classmethod
    def from_excel(cls, path):
        meta, prices, dates, benchmarks = CompsAnalysis.get_comps_data_from_excel(path, "Historical_prices")
        for frame in (prices, dates, benchmarks):
            frame.columns = frame.columns.map(str)
        meta["Ticker"] = meta["Ticker"].astype(str)
        if meta.empty or meta["Ticker"].duplicated().any():
            raise ValueError("The workbook must contain unique peer tickers.")
        workbook = openpyxl.load_workbook(path, data_only=True)
        try:
            missing = set(meta["Ticker"]) - set(workbook.sheetnames)
            if missing:
                raise ValueError(f"Missing peer worksheets: {', '.join(sorted(missing))}")
            profiles = [
                dict(zip(PROFILE_FIELDS, Company.get_attributes_from_excel_sheet(workbook[ticker])))
                for ticker in workbook.sheetnames if ticker in set(meta["Ticker"])
            ]
        finally:
            workbook.close()
        return cls(meta.set_index("Ticker"), prices, dates, benchmarks, profiles)

    def analyze(self, company, date):
        metadata = self.metadata.copy()
        rates = fetchers.get_tax_rates_from_CSDB(
            country_codes=metadata["Country"].dropna().tolist(), years=min(date.year, 2023),
        ).set_index("code")["tax_rate"] / 100
        metadata["Tax"] = metadata["Country"].map(rates)
        peers = []
        for profile in self.profiles:
            ticker = profile["symbol"]
            peers.append(Company(
                **profile, analysis_date=date, leverage=metadata["Leverage"].fillna(0).at[ticker],
                country=metadata["Country"].fillna("").at[ticker], tax_rate=metadata["Tax"].fillna(0).at[ticker],
                prices_df=bv.get_comps_prices_data_indexed_by_date(
                    self.dates[ticker], self.prices[ticker], self.benchmarks[ticker],
                ),
            ))
        return CompsAnalysis(
            main_company=company, analysis_date=date, comps_list=peers, comps_meta_df=metadata,
            comps_prices=self.prices, comps_dates=self.dates, comps_market=self.benchmarks,
            period={"vol": "3 Years", "beta": "3 Years"},
        )

    def to_state(self):
        def encode(frame):
            return frame.to_json(orient="split", date_format="iso", double_precision=15)

        return {
            "metadata": encode(self.metadata), "prices": encode(self.prices),
            "dates": encode(self.dates), "benchmarks": encode(self.benchmarks),
            "profiles": [
                {key: encode(value) if isinstance(value, pd.DataFrame) else
                 (None if pd.isna(value) else str(value)) for key, value in profile.items()}
                for profile in self.profiles
            ],
        }

    @classmethod
    def from_state(cls, state):
        def decode(value):
            return pd.read_json(StringIO(value), orient="split", dtype=False, convert_axes=False)

        metadata = decode(state["metadata"]).rename_axis("Ticker")
        profiles = [
            {key: decode(value) if key in ("balance_sheet", "income_statement") and value is not None
             else value for key, value in profile.items()}
            for profile in state["profiles"]
        ]
        return cls(metadata, decode(state["prices"]), decode(state["dates"]), decode(state["benchmarks"]), profiles)
