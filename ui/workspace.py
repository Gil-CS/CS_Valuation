import json
import os
from dataclasses import asdict
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

from CSCORE.Comps.comps import CompsAnalysis
from CSCORE.Comps.dataset import CompsDataset
from CSCORE.Estimations.beta_vol import HISTORICAL_STATISTICS_VERSION
from services.gemini_service import JSON_TEMPLATE, MARKET_JSON_TEMPLATE
from ui.engagement import EngagementDetails


VERSION = 1


def capture_workspace(window):
    def research_state(page):
        return {
            "query": page.search_input.text(), "language": page.language,
            "result": page.analysis_data, "raw_view": page.show_json,
        }

    market = window.market_page
    comps = window.comps_page
    engagement = asdict(window.engagement)
    if window.engagement.valuation_date:
        engagement["valuation_date"] = window.engagement.valuation_date.isoformat()
    state = {
        "version": VERSION,
        "page": window.content_stack.currentIndex(),
        "rbic_path": window.rbic_page.selected_path(),
        "rbic_recommendation": window.rbic_page.recommendation,
        "engagement": engagement,
        "company": research_state(window.search_page),
        "market": {
            **research_state(market), "title": market.result_title, "context": market.company_context_str,
            "company_name": market.company_name, "product": market.main_product_name,
        },
        "comps": {
            "language": comps.language, "dataset": comps.dataset.to_state() if comps.dataset is not None else None,
            "excel_name": comps.excel_filename, "saved_input": comps.excel_json_content,
            "saved_name": comps.excel_json_filename,
            "analysis": json.loads(comps.comps_analysis_object.to_json(include_workspace_state=True))
            if comps.comps_analysis_object is not None else None,
            "statistic": getattr(comps, "selected_stat", "vol"),
            "tab": comps.results_tabs.currentIndex(),
            "ratio_dashboard": comps.ratio_dashboard.snapshot() if comps.comps_analysis_object is not None else None,
        },
    }
    return state, dict(comps.chart_previews)


def save_workspace(path, window):
    path = Path(path)
    state, previews = capture_workspace(window)
    temporary = NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with temporary, ZipFile(temporary, "w", compression=ZIP_DEFLATED) as archive:
            entries = []
            for index, (key, png) in enumerate(previews.items()):
                name = f"charts/{index}.png"
                archive.writestr(name, png)
                entries.append([list(key), name])
            state["chart_previews"] = entries
            archive.writestr("session.json", json.dumps(state, ensure_ascii=False))
        os.replace(temporary.name, path)
    finally:
        Path(temporary.name).unlink(missing_ok=True)


def open_workspace(path, window):
    with ZipFile(path) as archive:
        state = json.loads(archive.read("session.json"))
        if state.get("version") != VERSION:
            raise ValueError("This workspace version is unsupported.")
        previews = {tuple(key): archive.read(name) for key, name in state["chart_previews"]}

    details = dict(state["engagement"])
    if details["valuation_date"]:
        details["valuation_date"] = date.fromisoformat(details["valuation_date"])
    engagement = EngagementDetails(**details)
    if not 0 <= state["page"] < window.content_stack.count():
        raise ValueError("The workspace has an invalid active page.")
    for key, schema in (("company", JSON_TEMPLATE), ("market", MARKET_JSON_TEMPLATE)):
        research = state[key]
        if research["language"] not in ("English", "Hebrew"):
            raise ValueError("The workspace has an unsupported language.")
        if research["result"] is not None and not schema.keys() <= research["result"].keys():
            raise ValueError("The workspace contains an incomplete research result.")
    comps_state = state["comps"]
    if comps_state["language"] not in ("English", "Hebrew") or comps_state["statistic"] not in ("vol", "beta"):
        raise ValueError("The workspace has invalid comps settings.")
    dataset = CompsDataset.from_state(comps_state["dataset"]) if comps_state["dataset"] is not None else None
    saved_analysis = comps_state["analysis"]
    analysis = CompsAnalysis.from_json(json.dumps(saved_analysis)) if saved_analysis is not None else None
    if saved_analysis is not None and saved_analysis.get("statistics_version") != HISTORICAL_STATISTICS_VERSION:
        previews = {}

    window.set_engagement(engagement, prefill=False)
    market = window.market_page
    market_state = state["market"]
    market.company_context_str = market_state["context"]
    market.company_name = market_state["company_name"]
    market.main_product_name = market_state["product"]
    market.result_title = market_state["title"]
    market.context_frame.setVisible(bool(market.company_context_str))
    for page, key in ((window.search_page, "company"), (market, "market")):
        research = state[key]
        page.analysis_data = None
        page.show_json = False
        page.language = research["language"]
        page.update_translations()
        page.search_input.setText(research["query"])
        page.status_lbl.hide()
        page.scroll_area.hide()
        if research["result"] is not None:
            page.on_analysis_success(research["result"])
            if research["raw_view"]:
                page.toggle_json_view()

    comps = window.comps_page
    comps.comps_analysis_object = None
    comps.dataset = dataset
    comps.excel_filename = comps_state["excel_name"]
    comps.excel_json_content = comps_state["saved_input"]
    comps.excel_json_filename = comps_state["saved_name"]
    comps.language = comps_state["language"]
    comps.status_lbl.hide()
    comps.results_scroll.hide()
    comps.btn_download.setEnabled(False)
    comps.btn_save_json.setEnabled(False)
    comps.update_translations()
    if analysis is not None:
        tab = comps_state["tab"]
        if tab > 0 and "ratio_dashboard" not in comps_state:
            tab += 1
        comps.on_analysis_success(
            analysis, statistic=comps_state["statistic"], previews=previews,
            tab=tab, ratio_state=comps_state.get("ratio_dashboard"),
        )
    else:
        comps.chart_previews = {}
    window.rbic_page.select_path(state.get("rbic_path", []))
    window.rbic_page.set_recommendation(state.get("rbic_recommendation"))
    window.switch_page(state["page"])
