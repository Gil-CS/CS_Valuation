from dataclasses import dataclass
from pathlib import Path

from openpyxl import load_workbook


WORKBOOK_PATH = (
    Path(__file__).resolve().parents[2] / "resources" / "RBIC tree" / "_rbics matrix_.xlsx"
)
LEVEL_COUNT = 6


@dataclass(frozen=True)
class RBICGroup:
    code: str
    name: str
    descriptions: tuple[str, ...]


def load_rbic_tree(path=WORKBOOK_PATH):
    """Index each branch's immediate groups by its parent path of RBIC codes."""
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook["post_tax_matrix"] if "post_tax_matrix" in workbook.sheetnames else workbook.active
        rows = sheet.values
        headers = {str(value).strip().lower(): column for column, value in enumerate(next(rows))}
        levels = []
        for level in range(1, LEVEL_COUNT + 1):
            prefix = f"l{level}_"
            description = next(
                (headers[prefix + field] for field in ("description", "desc", "descr") if prefix + field in headers),
                None,
            )
            columns = (headers.get(prefix + "id"), headers.get(prefix + "name"), description)
            if any(column is None for column in columns):
                raise ValueError(f"Missing ID, name, or description column for RBIC level {level}.")
            levels.append(columns)

        branches = {}
        for row_number, row in enumerate(rows, 2):
            if all(value is None for value in row):
                continue
            parent = ()
            for code_column, name_column, description_column in levels:
                code, name, description = (row[column] for column in (code_column, name_column, description_column))
                if code is None or not isinstance(name, str) or not name.strip():
                    raise ValueError(f"Missing group code or name on worksheet row {row_number}.")
                code, name = str(code).strip(), name.strip()
                description = str(description or "").strip()
                children = branches.setdefault(parent, {})
                existing = children.get(code)
                if existing and existing.name != name:
                    raise ValueError(f"Inconsistent group name for {code} on worksheet row {row_number}.")
                descriptions = existing.descriptions if existing else ()
                if description and description not in descriptions:
                    descriptions += (description,)
                children[code] = RBICGroup(code, name, descriptions)
                parent = (*parent, code)
    finally:
        workbook.close()

    if not branches:
        raise ValueError("The workbook contains no RBIC groups.")
    return branches
