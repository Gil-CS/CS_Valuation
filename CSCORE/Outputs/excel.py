################################################################################
# Imports
################################################################################

import io
import os
from copy import copy
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import numpy as np
import openpyxl
import pandas as pd
from openpyxl import Workbook
from openpyxl.drawing.image import Image
from openpyxl.styles import (Alignment, Border, Font, PatternFill, Side)
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows
from scipy.ndimage import label

from CSCORE.Data.API import fetchers

################################################################################
# Excel
################################################################################


def extract_subtables(df):
    # Convert to boolean array: True = non-empty
    mask = df.notna().values & (df.astype(str).values != "")

    # Label connected regions
    structure = np.array([[1, 1, 1], [1, 1, 1], [1, 1, 1]])  # 8-connectivity
    labeled, ncomponents = label(mask, structure=structure)

    # Extract each block
    subtables = []
    for i in range(1, ncomponents + 1):
        loc = np.argwhere(labeled == i)
        rmin, cmin = loc.min(axis=0)
        rmax, cmax = loc.max(axis=0)
        sub_df = df.iloc[rmin : rmax + 1, cmin : cmax + 1]
        subtables.append(sub_df)

    return subtables


################################################################################
# CS Styles
################################################################################


def CS_styles() -> dict:
    """
    CS styles

    Returns:
        dict: the styles
    """
    styles = {
        # header styles
        "Header_Font": Font(name="Noto Sans", size=9.5, bold=True, color="FFFFFF"),
        "Header_Fill": PatternFill(fill_type="solid", fgColor="718cab"),
        "Header_Alignment": Alignment(horizontal="center", vertical="center"),
        "Header_Border": Border(bottom=Side(style="thin", color="CDCDCD"), top=Side(style="thin", color="CDCDCD")),
        # non-header styles:
        "Data_Font": Font(name="Noto Sans (Body)", size=9.5),
        "Data_Alignment": Alignment(horizontal="center", vertical="center"),
        "Odd_Fill": PatternFill(fill_type="solid", fgColor="F4F4F4"),
        "Even_Fill": PatternFill(fill_type="solid", fgColor="FFFFFF"),
        "Border": Border(bottom=Side(style="thin", color="CDCDCD")),
    }
    return styles


################################################################################
# CS Number Formats
################################################################################


def CS_number_formats() -> dict:
    """
    the possible number formats

    Returns:
        dict: the number formats
    """
    number_formats = {
        "percent": "0.00%",
        "date": "DD/MM/YYYY",
        "number_no_decimal_points": "#,###;(#,###);;",
        "number_one_decimal_point": "0.0;(0.0);;",
        "number_two_decimal_points": "0.00;(0.00);;",
        "number_three_decimal_points": "0.000;(0.000);;",
        "number_four_decimal_points": "0.0000;(0.0000);;",
        "str": "General",
    }

    return number_formats


################################################################################
# Set Number Format
################################################################################


def set_number_format(
    data: any,
) -> str:
    """_summary_

    Args:
        data (any): the data to format

    Returns:
        str: the format
    """

    formats = CS_number_formats()
    if type(data) == int:
        format = formats["number_no_decimal_points"]
    elif type(data) == float:
        if abs(data) > 100:
            format = formats["number_no_decimal_points"]
        elif abs(data) > 10:
            format = formats["number_one_decimal_point"]
        elif abs(data) > 1:
            format = formats["number_two_decimal_points"]
        elif abs(data) > 0.1:
            format = formats["number_three_decimal_points"]
        else:
            format = formats["number_four_decimal_points"]
    elif type(data) == str:
        format = formats["str"]
    elif isinstance(data, pd._libs.tslibs.timestamps.Timestamp):
        format = formats["date"]
    else:
        format = formats["str"]

    return format


################################################################################
# Get String Length
################################################################################


def get_str_length(
    value: any,
    format: str,
) -> int:
    """
    calculates the str length of a cell value, given its format

    Args:
        value (any): the cell value
        format (str): the cell format

    Returns:
        int: the length of the formatted cell value as a string
    """

    if format == "0.00%":
        str_length = len(str(f"{value: .2%}"))
    elif format == "DD/MM/YYYY":
        str_length = len(str(format))
    elif format == "#,###;(#,###)":
        str_value = f"{value: .0f}" if value >= 0 else f"({-value: .0f})"
        str_length = len(str(str_value))
    elif format == "0.0;(0.0)":
        str_value = f"{value: .1f}" if value >= 0 else f"({-value: .1f})"
        str_length = len(str(str_value))
    elif format == "0.00;(0.00)":
        str_value = f"{value: .2f}" if value >= 0 else f"({-value: .2f})"
        str_length = len(str(str_value))
    elif format == "0.000;(0.000)":
        str_value = f"{value: .3f}" if value >= 0 else f"({-value: .3f})"
        str_length = len(str(str_value))
    elif format == "0.0000;(0.0000)":
        str_value = f"{value: .4f}" if value >= 0 else f"({-value: .4f})"
        str_length = len(str(str_value))
    else:
        str_length = len(str(f"{value}"))

    return str_length


#################################################################################
# Worksheet Manipulation
#################################################################################


def copy_sheet(
    source_sheet: openpyxl.worksheet.worksheet.Worksheet, target_sheet: openpyxl.worksheet.worksheet.Worksheet
) -> None:
    """Copy the source_sheet into the target_sheet, including all values, formatting, Worksheet attributes, etc.
    The sheets can belong to different workbooks.

    Args:
        source_sheet (openpyxl.worksheet.worksheet.Worksheet): Source sheet.
        target_sheet (openpyxl.worksheet.worksheet.Worksheet): Target sheet.
    """
    copy_cells(source_sheet, target_sheet)  # cell values and styles
    copy_sheet_attributes(source_sheet, target_sheet)


def copy_sheet_attributes(
    source_sheet: openpyxl.worksheet.worksheet.Worksheet, target_sheet: openpyxl.worksheet.worksheet.Worksheet
) -> None:
    """Copy the source_sheet attributes into the target_sheet.

    Args:
        source_sheet (openpyxl.worksheet.worksheet.Worksheet): Source sheet.
        target_sheet (openpyxl.worksheet.worksheet.Worksheet): Target sheet.
    """
    target_sheet.sheet_format = copy(source_sheet.sheet_format)
    target_sheet.sheet_properties = copy(source_sheet.sheet_properties)
    target_sheet.merged_cells = copy(source_sheet.merged_cells)
    target_sheet.page_margins = copy(source_sheet.page_margins)
    target_sheet.freeze_panes = copy(source_sheet.freeze_panes)
    target_sheet._images = [copy(img) for img in source_sheet._images]
    target_sheet.sheet_view.showGridLines = copy(source_sheet.sheet_view.showGridLines)
    target_sheet.sheet_view.selection[0].activeCell = copy(source_sheet.active_cell)
    target_sheet.sheet_view.selection[0].sqref = copy(source_sheet.active_cell)

    # set row dimensions
    # So you cannot copy the row_dimensions attribute. Does not work (because of meta data in the attribute I think). So we copy every row's row_dimensions. That seems to work.
    for rn in source_sheet.row_dimensions.keys():
        target_sheet.row_dimensions[rn] = copy(source_sheet.row_dimensions[rn])

    if source_sheet.sheet_format.defaultColWidth is not None:
        target_sheet.sheet_format.defaultColWidth = copy(source_sheet.sheet_format.defaultColWidth)

    # set specific column width and hidden property
    # we cannot copy the entire column_dimensions attribute so we copy selected attributes
    for key, value in source_sheet.column_dimensions.items():
        target_sheet.column_dimensions[key].min = copy(
            source_sheet.column_dimensions[key].min
        )  # Excel actually groups multiple columns under 1 key. Use the min max attribute to also group the columns in the targetSheet
        target_sheet.column_dimensions[key].max = copy(
            source_sheet.column_dimensions[key].max
        )  # https://stackoverflow.com/questions/36417278/openpyxl-can-not-read-consecutive-hidden-columns discussed the issue. Note that this is also the case for the width, not only the hidden property
        target_sheet.column_dimensions[key].width = copy(
            source_sheet.column_dimensions[key].width
        )  # set width for every column
        target_sheet.column_dimensions[key].hidden = copy(source_sheet.column_dimensions[key].hidden)


def copy_cells(
    source_sheet: openpyxl.worksheet.worksheet.Worksheet, target_sheet: openpyxl.worksheet.worksheet.Worksheet
) -> None:
    """Copy all the cells from the source_sheet to the target_sheet, including formatting.

    Args:
        source_sheet (openpyxl.worksheet.worksheet.Worksheet): Source sheet.
        target_sheet (openpyxl.worksheet.worksheet.Worksheet): Target sheet.
    """
    for row in source_sheet.iter_rows():
        for source_cell in row:
            target_cell = target_sheet[source_cell.coordinate]

            target_cell.value = source_cell.value
            target_cell.data_type = source_cell.data_type

            if source_cell.has_style:
                target_cell.font = copy(source_cell.font)
                target_cell.border = copy(source_cell.border)
                target_cell.fill = copy(source_cell.fill)
                target_cell.number_format = copy(source_cell.number_format)
                target_cell.protection = copy(source_cell.protection)
                target_cell.alignment = copy(source_cell.alignment)

            if source_cell.hyperlink:
                target_cell.hyperlink = copy(source_cell.hyperlink)

            if source_cell.comment:
                target_cell.comment = copy(source_cell.comment)


################################################################################
# DataFrame to Worksheet
################################################################################


def df_to_ws(
    df: pd.DataFrame,
    ws: openpyxl.worksheet.worksheet.Worksheet,
    row_to_insert: int = 1,
    col_to_insert: int = 1,
    col_formats: Dict[str, str] = None,
    row_formats: Dict[str, str] = None,
    cols_width: dict = None,
) -> tuple:
    """
    writes a pandas DataFrame to a given excel worksheet

    Args:
        df (pd.DataFrame): The DataFrame to write to the worksheet.
        ws (openpyxl.worksheet.worksheet.Worksheet): The worksheet to write the DataFrame to.
        row_to_insert (int, optional): The row the DataFrame's header will be inserted to. Defaults to 1.
        col_to_insert (int, optional): The column the DataFrame's header will be inserted to. Defaults to 1.
        col_formats (Dict[str, str], optional): a dict with a number format by column
        row_formats (Dict[str, str], optional): a dict with a number format by row
        cols_width (dict[col, int], optional): a dict with cols width

    Returns:
        tuple[worksheet, int, Dict[int, int]]: The worksheet with the DataFrame written to it, the next empty row and the columns width.
    """
    # get the styles dict
    styles = CS_styles()
    # if no cols_width dict was given then create a cols_width dict
    if not cols_width:
        cols_width = {}

    for r_idx, row in enumerate(dataframe_to_rows(df, index=False, header=True)):
        for c_idx, value in enumerate(row):
            cell = ws.cell(row=row_to_insert + r_idx, column=col_to_insert + c_idx)
            cell.value = value
            if r_idx == 0:
                cell.font = styles["Header_Font"]
                cell.fill = styles["Header_Fill"]
                cell.alignment = styles["Header_Alignment"]
                cell.border = styles["Header_Border"]
                format = set_number_format(value)
                cell.number_format = format
            else:
                fill = styles["Odd_Fill"] if r_idx % 2 == 0 else styles["Even_Fill"]
                cell.font = styles["Data_Font"]
                cell.alignment = styles["Data_Alignment"]
                cell.fill = fill
                cell.border = styles["Border"]
                if col_formats:
                    col = df.columns[c_idx]
                    if col in col_formats.keys():
                        format = col_formats[col]
                    else:
                        format = set_number_format(value)
                elif row_formats:
                    if r_idx in row_formats.keys():
                        format = row_formats[r_idx]
                    else:
                        format = set_number_format(value)
                else:
                    format = set_number_format(value)
                cell.number_format = format
            cell_width = get_str_length(value, format)
            if cell.column_letter in cols_width.keys():
                col_width = cols_width[cell.column_letter]
            else:
                col_width = 0
            try:
                if cell_width > col_width:
                    col_width = cell_width
                    cols_width[cell.column_letter] = col_width
            except:
                pass
    next_empty_row = row_to_insert + r_idx + 1
    return ws, next_empty_row, cols_width


################################################################################
# Get CS Logo
################################################################################


def get_cs_logo() -> io.BytesIO:
    """Get the CS logo as bytesIO object.

    Returns:
        io.BytesIO: CS Logo.
    """
    __cs_logo_bytes__ = fetchers.get_cs_logo()

    img_obj = io.BytesIO(__cs_logo_bytes__)
    img = openpyxl.drawing.image.Image(img_obj)
    return img


################################################################################
# Add Logo to Worksheet Beginning
################################################################################


def add_logo_to_ws_beginning(
    sheet: openpyxl.worksheet.worksheet.Worksheet, span_rows: int = 3, extra_sep_row: bool = False
) -> None:
    """Add logo to excel sheet in the first `span_rows` rows.
    Also change view to remove grid lines, and change selected
    active cell to one row below the logo.

    Args:
        sheet (Worksheet): Worksheet.
        span_rows (int, optional): Number of rows to span the logo. Defaults to 3.
        extra_sep_row (bool, optional): Add another extra separating row. Defaults to False.
    """
    assert span_rows > 1, f"`span_rows` must be integer larger than 1. Got {span_rows}"
    img = get_cs_logo()

    # Add to the beginning of the worksheet - insert new rows
    # Bump row heights `span_rows` rows down.
    insert_rows = span_rows + (1 if extra_sep_row else 0)
    sheet.insert_rows(idx=0, amount=insert_rows)
    bump_rows = {k + insert_rows: v for k, v in sheet.row_dimensions.items()}
    sheet.row_dimensions.clear()
    sheet.row_dimensions.update(bump_rows)

    # Resize image and anchor to A1
    height = 60.5 * span_rows / 3  # based on 60.5 for 3 rows
    # ratio = height / img.height
    img.height = height
    # img.width = img.width * ratio
    # Calculate the total width of the columns to span
    # img_width = sum(ws.column_dimensions[get_column_letter(col)].width or ws.default_column_dimension.width for col in range(1, span_cols + 1))
    img.anchor = "A1"
    sheet.add_image(img)

    fill = PatternFill(start_color="002C43", end_color="002C43", fill_type="solid")  # Deep blue
    height = openpyxl.utils.units.pixels_to_points(img.height) / span_rows * 1.02
    header_right_col = max(sheet.max_column, 8)
    for i in range(1, span_rows + 1):
        sheet.row_dimensions[i].height = height
        for c_idx in range(1, header_right_col + 1):
            cell = sheet.cell(row=i, column=c_idx)
            cell.fill = fill

    # Add Website and mail hyperlinks
    cell = sheet.cell(row=span_rows - 1, column=header_right_col)
    cell.hyperlink = "https://cstructure.co"
    cell.value = "https://cstructure.co"
    cell.font = Font(color="71B62C")  # Our green
    cell.alignment = Alignment(horizontal="right", vertical="center")

    cell = sheet.cell(row=span_rows, column=header_right_col)
    cell.hyperlink = "mailto:info@cstructure.co"
    cell.value = "info@cstructure.co"
    cell.font = Font(color="71B62C")  # Our green
    cell.alignment = Alignment(horizontal="right", vertical="center")

    # Dont show grid lines
    sheet.sheet_view.showGridLines = False

    # Change active cell to be one row lower than logo, not to be on logo
    sheet.sheet_view.selection[0].activeCell = f"A{span_rows+1}"
    sheet.sheet_view.selection[0].sqref = f"A{span_rows+1}"


################################################################################
# Set Column Formats
################################################################################


def set_column_formats(ws, column_formats):
    """
    Set formats for each column in the worksheet.

    Args:
        ws (openpyxl.worksheet.worksheet.Worksheet): The worksheet to format.
        column_formats (dict): A dictionary mapping column letters or indices to their formats.
    """
    for col, fmt in column_formats.items():
        col_letter = col if isinstance(col, str) else get_column_letter(col)
        for cell in ws[col_letter]:
            cell.number_format = fmt


################################################################################
# Autofit Column Widths
################################################################################


def autofit_column_widths(ws):
    """
    Auto-fit the width of each column to the content.

    Args:
        ws (openpyxl.worksheet.worksheet.Worksheet): The worksheet to adjust.
    """
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter  # Get the column name
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = max_length + 2
        ws.column_dimensions[column].width = adjusted_width


################################################################################
# Formatted Excel
################################################################################


def formatted_excel(
    data: pd.DataFrame,
    ws: openpyxl.worksheet.worksheet.Worksheet,
    use_index: bool = False,
    row_to_insert: int = 1,
    col_to_insert: int = 1,
    col_formats: Dict[str, str] = None,
    row_formats: Dict[str, str] = None,
    cols_width: dict = None,
) -> openpyxl.worksheet.worksheet.Worksheet:
    """_summary_

    Args:
        data (pd.DataFrame): the DataFrame to write to the worksheet.
        ws (openpyxl.worksheet.worksheet.Worksheet): the worksheet to write the DataFrame to.
        use_index (bool, optional): boolean to include the index in the DataFrame.

    Returns:
        openpyxl.worksheet.worksheet.Worksheet: _description_
    """

    data_to_write: pd.DataFrame = data.reset_index() if use_index else data

    # write the dataframe to the worksheet
    ws, next_empty_row, cols_width = df_to_ws(
        data_to_write, ws, row_to_insert, col_to_insert, col_formats, row_formats, cols_width
    )

    # Auto-fit column widths
    autofit_column_widths(ws)

    return next_empty_row, cols_width


################################################################################
# Write DataFrame to Excel
################################################################################

################################################################################
# Single Sheet Single DF
################################################################################


def single_sheet_single_df_ws(
    ws: openpyxl.worksheet.worksheet.Worksheet,
    data: pd.DataFrame,
    add_logo: bool = False,
    add_space: bool = False,
    use_index: bool = False,
    row_to_insert: int = 1,
    col_to_insert: int = 1,
):
    """Write a single DataFrame to a single worksheet in an Excel file.

    Args:
        ws (openpyxl.worksheet.worksheet.Worksheet): The worksheet to write the DataFrame to.
        data (pd.DataFrame): The DataFrame to write to the worksheet.
        add_logo (bool, optional): If True, the logo will be added at the beginning of the worksheet. Defaults to False.
        add_space (bool, optional): If True, an extra space will be added after the DataFrame. Defaults to False.
        use_index (bool, optional): If True, the index will be included in the DataFrame. Defaults to False.
        row_to_insert (int, optional): The row to insert the DataFrame into. Defaults to 1.
        col_to_insert (int, optional): The column to insert the DataFrame into. Defaults to 1.
    """

    # Write the DataFrame to the worksheet
    max_row, max_col = formatted_excel(
        data=data,
        ws=ws,
        use_index=use_index,
        row_to_insert=row_to_insert,
        col_to_insert=col_to_insert,
    )

    # Add logo and extra space if needed
    if add_space:
        ws.append([" "])
    if add_logo:
        add_logo_to_ws_beginning(ws, extra_sep_row=True)
    return max_row, max_col


################################################################################
# Single Sheet Multiple DF
################################################################################


def single_sheet_multiple_df_ws(
    ws: openpyxl.worksheet.worksheet.Worksheet,
    data: List[pd.DataFrame],
    add_logo: bool = False,
    use_index: List[bool] = False,
    row_to_insert: int = 1,
    col_to_insert: int = 1,
):
    """Write multiple DataFrames to a single worksheet in an Excel file.

    Args:
        ws (openpyxl.worksheet.worksheet.Worksheet): The worksheet to write the DataFrames to.
        data (List[pd.DataFrame]): List of DataFrames to write to the worksheet.
        add_logo (bool, optional): If True, the logo will be added at the beginning of the worksheet. Defaults to False.
        use_index (bool, optional): If True, the index will be included in the DataFrame. Defaults to False.
        row_to_insert (int, optional): The row to insert the DataFrame into. Defaults to 1.
        col_to_insert (int, optional): The column to insert the DataFrame into. Defaults to 1.
    """

    n: int = len(data) if not isinstance(data, pd.DataFrame) else 1
    data: List[pd.DataFrame] = data if isinstance(data, list) else [data]

    # Construct a DataFrame to summarize the styling of each DataFrame in the sheet
    format_data_for_dfs: pd.DataFrame = pd.DataFrame(index=np.arange(n))
    format_data_for_dfs["use_index"] = use_index if isinstance(use_index, list) else [use_index] * n

    # Write each DataFrame to the worksheet, with space in between
    for i, row in format_data_for_dfs.iterrows():
        max_row, max_col = single_sheet_single_df_ws(
            ws=ws,
            data=data[i],
            use_index=row.use_index,
            add_space=True,
            row_to_insert=row_to_insert,
            col_to_insert=col_to_insert,
        )
        row_to_insert = max_row + 1
    if add_logo:
        add_logo_to_ws_beginning(ws, extra_sep_row=True)


################################################################################
# Multiple Sheet Single DF
################################################################################


def multiple_sheet_single_df_wb(
    wb: Workbook,
    data: List[pd.DataFrame],
    sheets: List[str],
    add_logo: List[bool] = False,
    use_index: List[bool] = False,
    row_to_insert: int = 1,
    col_to_insert: int = 1,
):
    """Write a single DataFrame to a single worksheet, multiple times, in an Excel file.

    Args:
        wb (Workbook): The workbook to write the DataFrame to.
        data (List[pd.DataFrame]): List of DataFrames to write to the worksheet.
        sheets (List[str]): List of sheet names to write the DataFrames to.
        add_logo (bool, optional): If True, the logo will be added at the beginning of the worksheet. Defaults to False.
        use_index (bool, optional): If True, the index will be included in the DataFrame. Defaults to False.
        row_to_insert (int, optional): The row to insert the DataFrame into. Defaults to 1.
        col_to_insert (int, optional): The column to insert the DataFrame into. Defaults to 1.
    """

    # Avoid errors regarding the length of the data and sheet names
    if len(data) != len(sheets):
        raise ValueError("The number of DataFrames and sheet names must be equal.")

    # Avoid errors regarding the length of the data and styling arguments
    N = len(data)
    for arg_name, arg in zip(["add_logo", "use_index"], [add_logo, use_index]):
        if isinstance(arg, List):
            if len(arg) != N:
                raise ValueError(f"The number of {arg_name} and sheet names must be equal.")
        else:
            if not isinstance(arg, bool) and arg_name in ["add_logo", "use_index"]:
                raise ValueError(f"{arg_name} must be a list of booleans in case of Multiple Sheet Single DF")

    # Construct a DataFrame to summarize the styling of each DataFrame
    format_data_for_dfs: pd.DataFrame = pd.DataFrame(index=np.arange(len(data)))
    format_data_for_dfs["df"] = data
    format_data_for_dfs["sheet_name"] = sheets
    format_data_for_dfs["add_logo"] = add_logo
    format_data_for_dfs["use_index"] = use_index

    ws = wb.active
    ws.title = sheets[0]

    # Write each DataFrame to a separate worksheet
    for i, row in format_data_for_dfs.iterrows():
        if i > 0:
            ws = wb.create_sheet(title=row.sheet_name)
        single_sheet_single_df_ws(ws=ws, data=row.df, add_logo=row.add_logo, use_index=row.use_index, add_space=False)


################################################################################
# Get Data Dict of Shits - Helper Function in the case of Multiple Sheet Multiple DF
################################################################################


def get_data_dict_of_shits(
    data: Dict[str, pd.DataFrame],
    logo_at_beginning: Union[bool, Dict[str, bool], List[bool]] = True,
    use_index: Union[bool, List[bool], Dict[str, List[bool]], List[List[bool]]] = False,
    ExcelStyle: Enum = None,
) -> Dict[str, List[Any]]:
    """Create a dictionary of data, percentage_labels, logo_at_beginning, and main_axis for each sheet.

    Args:
        data (Dict[str, pd.DataFrame]): The data to write to the Excel file.
        logo_at_beginning (Union[bool, Dict[str, bool], List[bool]], optional): Defaults to True.
        main_axis (Union[str, List[str]], optional): Defaults to "columns".


    Returns:
        Dict[str, List[Any]]: A dictionary of data, percentage_labels, logo_at_beginning, and main_axis for each sheet.
    """

    # Initialize the data_dict_of_shits, which will contain the data, percentage_labels, logo_at_beginning, and main_axis for each sheet
    data_dict_of_shits: dict = {key: [val] for key, val in data.items()}

    # Ultimately, percentage_labels, logo_at_beginning, and main_axis will be dictionaries specifying the styling df for each sheet
    # However, they can come in other forms, and we need to handle those

    # Handle logo_at_beginning
    if not isinstance(logo_at_beginning, dict):
        if not isinstance(logo_at_beginning, bool):  # Default value for logo_at_beginning is True
            raise ValueError(
                f"logo_at_beginning must be a dictionary or boolean in case of {ExcelStyle.MULTIPLE_SHEET_MULTIPLE_DF.name}"
            )
        else:
            # If logo_at_beginning is a boolean, we will add the same value for all sheets
            data_dict_of_shits = {key: val + [logo_at_beginning] for key, val in data_dict_of_shits.items()}
    else:
        # Otherwise, we will add the value for each sheet
        data_dict_of_shits = {key: val + [logo_at_beginning.get(key, True)] for key, val in data_dict_of_shits.items()}

    # Handle use_index
    if not isinstance(use_index, dict):
        if not isinstance(use_index, bool):  # Default value for use_index is False
            raise ValueError(
                f"use_index must be a dictionary or boolean in case of {ExcelStyle.MULTIPLE_SHEET_MULTIPLE_DF.name}"
            )
        else:
            # If use_index is a boolean, we will add the same value for all sheets
            data_dict_of_shits = {key: val + [use_index] for key, val in data_dict_of_shits.items()}
    else:
        # Otherwise, we will add the value for each sheet
        data_dict_of_shits = {key: val + [use_index.get(key, False)] for key, val in data_dict_of_shits.items()}

    return data_dict_of_shits


###############################################################################
# Main functions
###############################################################################


def write_CS_excel(
    data: Union[pd.DataFrame, Dict[str, pd.DataFrame], List[pd.DataFrame]] = None,
    filename: str = "output.xlsx",
    sheet_name: Union[str, List[str]] = None,
    multiple_sheet: bool = False,
    logo_at_beginning: Union[bool, Dict[str, bool], List[bool]] = True,
    use_index: Union[bool, List[bool], Dict[bool, List[bool]], List[List[bool]]] = False,
    figure_dict: Dict[str, io.BytesIO] = None,
    return_workbook: bool = False,
    save_to_file: bool = True,
) -> Optional[openpyxl.workbook.Workbook]:
    """Write a DataFrame or multiple DataFrames to an Excel file.
    There are four possible styles for the Excel file:
    1. Single DataFrame in a single worksheet
    2. Multiple DataFrames in a single worksheet
    3. Single DataFrame in a single worksheet, multiple sheets
    4. Multiple DataFrames in multiple worksheets

    Args:

        data (Union[pd.DataFrame, Dict[str, pd.DataFrame], List[pd.DataFrame]], optional):
        The data to write to the Excel file.
        Could be a single DataFrame, a dictionary of DataFrames (preferred) or a list of DataFrames.
        Defaults to None.

        filename (str, optional):
        a string representing the name of the Excel file. Defaults to "output.xlsx".

        sheet_name (Union[str, List[str]], optional):
        a string or a list of strings representing the name of the worksheet(s).
        if the data is a dictionary, the keys will be used as the sheet names.
        Deafults to None.

        multiple_sheet (bool, optional):
        a boolean representing whether to write the data to multiple sheets or not.
        Defaults to False

        logo_at_beginning (Union[bool, Dict[str, bool], List[bool]], optional):
        a list of boolean or a dictionary of booleans or a boolean representing whether to add the logo at the beginning of the worksheet(s) or not.
        Defaults to True.

        use_index (Union[bool, List[bool], Dict[str, List[bool]], List[List[bool]]], optional):
        a list of boolean or a dictionary of lists of booleans or a boolean representing whether to use the index of the DataFrame as the main axis or not.
        Defaults to False.

        figure_dict (Dict[str, io.BytesIO], optional):
        a dictionary of io.BytesIO objects representing the figures to add to the Excel file, as additional sheets.
        Defaults to None.

        return_workbook (bool, optional):
        a boolean representing whether to return the workbook or not.
        Defaults to False.

        save_to_file (bool, optional):
        a boolean representing whether to save the Excel file to the specified filename or not.
        Defaults to True.

    Returns:
        Optional[openpyxl.workbook.Workbook]: The workbook if return_workbook is True, otherwise None, and the workbook is saved to the specified filename if save_to_file is True.
    """

    # Initialize the workbook
    wb = Workbook()

    # Enum to determine the style of the Excel file
    class ExcelStyle(Enum):
        SINGLE_SHEET_SINGLE_DF = (not multiple_sheet) and (isinstance(data, pd.DataFrame))
        SINGLE_SHEET_MULTIPLE_DF = (not multiple_sheet) and (not isinstance(data, pd.DataFrame))
        MULTIPLE_SHEET_SINGLE_DF = multiple_sheet and (not isinstance(data, dict))
        MULTIPLE_SHEET_MULTIPLE_DF = multiple_sheet and (isinstance(data, dict))

    # Handle single DataFrame in a single worksheet
    if ExcelStyle.SINGLE_SHEET_SINGLE_DF.value:
        if not sheet_name:
            sheet_name = "Sheet1"

        ws = wb.active
        ws.title = sheet_name
        single_sheet_single_df_ws(
            ws=ws,
            data=data,
            add_logo=logo_at_beginning,
            use_index=use_index,
        )

    # Handle multiple DataFrames in a single worksheet
    elif ExcelStyle.SINGLE_SHEET_MULTIPLE_DF.value:
        if not sheet_name:
            sheet_name = "Sheet1"

        ws = wb.active
        ws.title = sheet_name

        single_sheet_multiple_df_ws(
            ws=ws,
            data=data,
            add_logo=logo_at_beginning,
            use_index=use_index,
        )

    # Handle single DataFrame in a single worksheet, multiple times
    elif ExcelStyle.MULTIPLE_SHEET_SINGLE_DF.value:
        if not sheet_name:
            sheet_name = ["Sheet" + str(i + 1) for i in range(len(data))]

        multiple_sheet_single_df_wb(
            wb=wb,
            data=data,
            sheets=sheet_name,
            add_logo=logo_at_beginning,
            use_index=use_index,
        )

    elif ExcelStyle.MULTIPLE_SHEET_MULTIPLE_DF.value:
        # Initialize the first worksheet
        ws = wb.active

        # Get the data_dict_of_shits
        data_dict_of_shits = get_data_dict_of_shits(
            data=data,
            logo_at_beginning=logo_at_beginning,
            use_index=use_index,
            ExcelStyle=ExcelStyle,
        )

        # Iterate over the data_dict_of_shits to write each sheet to the workbook
        for i, (sheet, sheet_data) in enumerate(data_dict_of_shits.items()):
            if i == 0:
                ws.title = sheet
            else:
                ws = wb.create_sheet(title=sheet)

            # Write the data to the worksheet
            single_sheet_multiple_df_ws(
                ws=ws,
                data=sheet_data[0],
                add_logo=sheet_data[1],
                use_index=sheet_data[2],
            )

    # Add figures to the workbook
    if figure_dict:
        for sheet, figure in figure_dict.items():

            # if the sheet already exists, we will use it
            if sheet in wb.sheetnames:
                ws = wb[sheet]
                # Initialize variables to track the top-right corner
                max_row = 0
                max_col = 0

                # Iterate through the cells to find the top-right corner
                for row in ws.iter_rows():
                    for cell in row:
                        if cell.value is not None:
                            max_row = max(max_row, cell.row)
                            max_col = max(max_col, cell.column)

                            # Get the top-right corner cell
                top_right_cell = ws.cell(row=1, column=max_col + 3)
                image_stream = figure
                # Create an Image object
                img = Image(image_stream)
                # Add the image to the worksheet
                ws.add_image(img, top_right_cell.coordinate)

            else:
                # Create a new worksheet
                ws = wb.create_sheet(title=sheet)
                # Create a BytesIO object from the image bytes
                image_stream = figure
                # Create an Image object
                img = Image(image_stream)
                # Add the image to the worksheet
                ws.add_image(img, "A5")
                # Add logo at the beginning of the worksheet
                add_logo_to_ws_beginning(ws, extra_sep_row=True)

    if return_workbook:
        return wb

    if save_to_file:
        # Save the workbook to the specified filename
        wb.save(filename=filename)