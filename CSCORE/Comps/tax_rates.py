from pathlib import Path

import pandas as pd
import pycountry


TAX_WORKBOOK = Path(__file__).resolve().parents[2] / "resources" / "Comps utils" / "tax_rate_by_country.xlsx"
COUNTRY_ALIASES = {
    "korea": "KR",
    "korea (south)": "KR",
    "south korea": "KR",
    "republic of korea": "KR",
    "united states of america": "US",
    "united states": "US",
    "united kingdom": "GB",
    "uk": "GB",
    "czech republic": "CZ",
    "turkey": "TR",
}


def country_code(value):
    if not isinstance(value, str) or not value.strip():
        return None
    name = " ".join(value.split())
    alias = COUNTRY_ALIASES.get(name.casefold())
    if alias:
        return alias
    try:
        return pycountry.countries.lookup(name).alpha_2
    except LookupError:
        return None


def corporate_tax_rates_as_of(valuation_date):
    """Return the latest available rate per country on or before the valuation year."""
    table = pd.read_excel(TAX_WORKBOOK, sheet_name="tax rates", index_col=0)
    eligible_years = sorted(
        (column for column in table.columns if str(column).isdigit() and int(column) <= valuation_date.year),
        key=int, reverse=True,
    )
    if not eligible_years:
        return pd.Series(dtype=float)
    numeric_rates = table[eligible_years].apply(pd.to_numeric, errors="coerce")
    latest = numeric_rates.bfill(axis=1).iloc[:, 0].div(100)
    latest.index = latest.index.map(country_code)
    return latest.loc[latest.index.notna()].dropna()
