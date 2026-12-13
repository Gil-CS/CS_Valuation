from dataclasses import dataclass
from statistics import median

import numpy as np
import pandas as pd

from CSCORE.Comps.statement_sections import split_income_statement


@dataclass(frozen=True)
class Observation:
    period: str
    date: pd.Timestamp | None
    value: float | None
    status: str


def collect_metrics(companies):
    metrics = {}
    for company in companies:
        sections = split_income_statement(company.Income_statement)
        for section in ("margins", "cost_ratios", "multiples", "working_capital"):
            frame = sections.get(section)
            if frame is None:
                continue
            periods = [(str(value), pd.to_datetime(str(value), errors="coerce")) for value in frame.columns]
            for label, row in frame.iterrows():
                if not isinstance(label, str) or not label.strip():
                    continue
                label = label.strip()
                normalized = label.casefold()
                if section == "multiples" and " x" not in normalized:
                    continue
                if section == "working_capital" and normalized != "wc_to_sales":
                    continue
                peer_observations = metrics.setdefault((section, label), {}).setdefault(str(company.Symbol), [])
                for (period, date), raw in zip(periods, row):
                    number = pd.to_numeric(raw, errors="coerce")
                    value = float(number) if pd.notna(number) and np.isfinite(number) else None
                    status = "Missing" if value is None else "Not meaningful" if section == "multiples" and value <= 0 else "Usable"
                    peer_observations.append(Observation(period, None if pd.isna(date) else date, value, status))
    return metrics


def observations_in_window(observations, as_of, years):
    start = as_of - pd.DateOffset(years=years) if years else None
    return [
        point for point in observations
        if (point.date is None and years is None)
        or (point.date is not None and point.date <= as_of and (start is None or point.date > start))
    ]


def summarize_peer(observations, use_latest=False):
    usable = [point for point in observations if point.status == "Usable"]
    dated = [point for point in observations if point.date is not None]
    latest = max(dated, key=lambda point: point.date, default=None)
    typical = median([point.value for point in usable]) if usable else None
    representative = (latest.value if latest and latest.status == "Usable" else None) if use_latest else typical
    return representative, typical, latest, len(usable)


def summarize_group(values):
    return tuple(np.quantile(values, [0.25, 0.5, 0.75])) if values else (None, None, None)
