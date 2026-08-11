import base64
import pandas as pd
import requests
import base64
import os
from typing import Union, List

#################################################################################
# Constants
#################################################################################

__URL__ = "http://0.0.0.0:8001"
__TABLES_URL__ = f"{__URL__}/tables"
__TABLE_URL__ = f"{__URL__}/table"
__YC_URL__ = f"{__URL__}/yield_curve"
__FLAGS_URL__ = f"{__URL__}/flag_images"
__BOI_FX_URL__ = f"{__URL__}/fx_boi"
__USD_FX_URL__ = f"{__URL__}/fx_usd"
__RBIC_SECTORS_URL__ = f"{__URL__}/rbic_sectors_hierarchy"
__RBIC_MAP_URL__ = f"{__URL__}/rbic_sectors_map"
__COMPS_SECTORS_URL__ = f"{__URL__}/comps_sectors_division"
__COMPS_GEO_URL__ = f"{__URL__}/comps_geo_scope"
__COMPS_DATA_URL__ = f"{__URL__}/comps_data"
__TAX_RATES_URL__ = f"{__URL__}/tax_rates"
__CS_IMAGES_URL__ = f"{__URL__}/cs_images"
__SIZE_PREM_URL__ = f"{__URL__}/size_premium"
__ERP_URL__ = f"{__URL__}/equity_risk_premium"
HEADERS = {"X-API-Key": "csdb-readonly-key-2025"}
__CS_LOGO_SMALL_PATH__ = os.path.join(os.path.dirname(__file__), 'static', 'Logo negative dark HRZ small.png')
# read the logo image as bytes
with open(__CS_LOGO_SMALL_PATH__, "rb") as f:
    __CS_LOGO_BINARY__ = f.read()

#################################################################################
# Yield Curve Fetcher
#################################################################################

def get_yield_curve_from_CSDB(
    start_date: pd.Timestamp = None,
    end_date: pd.Timestamp = None,
    dates: Union[pd.Timestamp, List[pd.Timestamp]] = None,
    denomination: Union[str, List[str]] = None,
) -> pd.DataFrame:
    """
    Fetches the yield curve (YC) table from the database for the given date range and denominations.

    Args:
        start_date (pd.Timestamp): Start date (inclusive).
        end_date (pd.Timestamp): End date (inclusive).
        denomination (str | list[str], optional): Denominations to filter by. Defaults to None, which fetches all.

    Returns:
        pd.DataFrame: YC rates table with dates as index and denominations as columns.
    """

    # Prepare query parameters
    params = {
        "start_date": start_date.strftime("%Y-%m-%d") if isinstance(start_date, pd.Timestamp) else start_date,
        "end_date": end_date.strftime("%Y-%m-%d") if isinstance(end_date, pd.Timestamp) else end_date,
        "denomination": (
            denomination if isinstance(denomination, str) else ",".join(denomination) if denomination else None
        ),
        "dates": (
            dates.strftime("%Y-%m-%d")
            if isinstance(dates, pd.Timestamp)
            else ",".join([d.strftime("%Y-%m-%d") for d in dates]) if isinstance(dates, list) else dates
        ),
    }

    # Make API request
    response = requests.get(__YC_URL__, headers=HEADERS, params=params)

    # Check response status
    if response.status_code == 200:
        YC_data = response.json()
        print(f"✅ Successfully retrieved YC data for {denomination}!")

        # Process and return the data as a DataFrame
        df = pd.DataFrame.from_records(YC_data, index="id").astype(
            {"denomination": "string", "date": "datetime64[ns]", "tenor": "float64", "interest_rate": "float64"}
        )
        return df
    else:
        print(f"❌ Failed to retrieve YC data: {response.status_code} - {response.text}")
        return None


OFFLINE_FLAGS = {
    "US": "iVBORw0KGgoAAAANSUhEUgAAACgAAAAVBAMAAADGNLEtAAAALVBMVEX////GU3LZjKGzGUINM2PsxtAYPWotT3hed5enma46WoBPa46zGkMkR3Jrgp+6ntXWAAAAiklEQVQY02Nwc0lJcQMSxghgw+CRVdaWkVXWooQEGFxaPLxKWjxcGJCBn1fJExAWRAJglUuAKlEEPdyXgA1A0e62LTu9bFt2CopF3iCh9LItKE5yX5tVe31tVgmq9pL0NLcy95RQJMAAdiUQo2ifCQUoKrECY0xgw6CEBWDXLogFYBfECrBahM1JAItMTcEiMDpsAAAAAElFTkSuQmCC",
    "IL": "iVBORw0KGgoAAAANSUhEUgAAACgAAAAdCAMAAADvl95BAAAAM1BMVEUAOLiOpuDe5fZ2k9k+aMn3+f1Kcc3///+/ze1aftEhUsEPQ7xjhdSmueYzX8bCz+7Aze2vtD63AAAAaElEQVQ4y+2TUQ7AIAhDUYGKOt39T7sLLINk/izZ+25KgZQQhMLCGoS+QHiZN3c0iwkr8+kKJZl11W6W5NmRy9Dj4FHYGZ0bARBq2cs4FQB0wneUkOMsgyMZ41sDWMxr72f+Kmyqwi0X1aYXnak9dEQAAAAASUVORK5CYII=",
    "GB": "iVBORw0KGgoAAAANSUhEUgAAACgAAAAUCAMAAADImI+JAAAANlBMVEX////w8vfyxcx8jbJCWpAOLHFVa5sBIWnIEC7WTGLnv8qAkLTheYpecqHx0digrMfz3+T21dqBS5WQAAAApUlEQVQoz8WTyxpFMAyEpyqOuhTv/7IntImmurAzC59kfsIIhA5wnn6iASMLgzbIT2Fk6joUaAUKBsiJm+kJ0iyuR1mQBam8Cex1dINkZ6EesSZwrR8JfdYWl7AcbCRw5ypytYmPpy6w3X6jL8HXL6PxOODgTPYEcnXmFe94cuBsdJzwpIFrRwK3WPkJLQqL2aUoUVisXjOvLizWWNyMVljrV0gz/wdhEi0lRIbcAAAAAElFTkSuQmCC",
    "CA": "iVBORw0KGgoAAAANSUhEUgAAACgAAAAUCAMAAADImI+JAAAASFBMVEX/////ubn/oqL/Z2f/Jib/09P/7e3/AAD/+/v/Gxv/W1v/rq7/eXn/nZ3/DAz/OTn/AwP/Pj7//Pz/QED/PT3/g4P/xsb/xcWY5npoAAAAkUlEQVQoz43TyQ7DIAxFUQbDNZCx4///aTdt00ohsXdPHIFsGce33E79nO5AvRjhGCxQVYs41fMbpUIVw9MzwHwKk4sA0aUj6IdW7iNAGEobfBfmBbgC3IAld6HKllhEuzDwV6HfjJ+2OPmjrlP5pJKOx5PfsuSTOWZZY61xlWxYiufDuD3eG2FrRpiSEe5+hRcblQ+AegtNbgAAAABJRU5ErkJggg==",
    "DE": "iVBORw0KGgoAAAANSUhEUgAAACgAAAAYAgMAAAD16ldTAAAACVBMVEUAAADdAAD/zgDGIigcAAAAFUlEQVQY02NgoBEIhQPqMlfBAVWZANYST7G6bxb2AAAAAElFTkSuQmCC",
    "FR": "iVBORw0KGgoAAAANSUhEUgAAACgAAAAbBAMAAAD8PtBdAAAAD1BMVEUAJlT////OESbvr7aqtsYrjF9NAAAAGUlEQVQoz2NgAAMWQTAwUgIDhlHBUUG8ggBpKyX5efKDZQAAAABJRU5ErkJggg==",
    "JP": "iVBORw0KGgoAAAANSUhEUgAAACgAAAAbCAMAAAA5zj1cAAAAOVBMVEW8AC3dfJPMPF7ILFHQTGvuvcjADzn////55urjkaXyzte9BTHqrbvDHEP++fr77/Hst8PmobHXZ4H4lhdsAAAAcUlEQVQ4y9XTuw6AIAyF4XKVclXf/2FNjDF0OMjgwj9/YWgLbZPRkjA4Zhc+YbB0Z8MYHp6efB7BmOgtRQyroQ6aCmEm0Q6hklBBqCXUEHoJPYRm9kUr4QkhS8gQttK70vBmHM1tRkyS/7me+Xtc+hdeTWcZDIhvaeAAAAAASUVORK5CYII=",
    "CN": "iVBORw0KGgoAAAANSUhEUgAAACgAAAAbCAMAAAA5zj1cAAAAOVBMVEXuHCX3jRL//wDuISPyURvvLCH6ugrwPh7xSRz0ZxjwNyD1ehX+6QP7wgn/+AH5ow793wX3lhHzXBqicYSuAAAAX0lEQVQYGe3BSRKCQBAAweplVgYB//9YY/QMdHgmk7+kxB1janvhhjD5mzvD+XHn3CKbriIJsG3lXMqqOipTMa4MVSegvo5d+KqdC61gwmQ5GyG9E+ALMS0XYhKPR9wHPPwBnsz8tAoAAAAASUVORK5CYII=",
    "CH": "iVBORw0KGgoAAAANSUhEUgAAACgAAoBAMAAAB+0KVeAAAAElBMVEX/AAD/////wMD/gID/YGD/8PBDRn5nAAAANklEQVQoz2NgGLzA2djYBENQUVBQaJALsigBQaCgoCiIdoAKMgsiAQN6C2J10lAJT9yJYfAAAHGvEL146aHXAAAAAElFTkSuQmCC",
    "AU": "iVBORw0KGgoAAAANSUhEUgAAACgAAAUCAMAAADImI+JAAAAdVBMVEUBIWn+/v8LKm8rRoLsS2lZa5sCI2rkACvAyNojP317jLGrtc2qtc3FzN1fc6FBWY/5w83ecIr+8vQRL3P5x9DY3ejU2OVeZpZLVIn709oYNndNZJacqcWLmrra3unVZ4Xy9Pj22uFEXJHIz94VM3XUZYPb3+rlcwqvAAAAz0lEQVQoz7WQyRKDIBBEB2STRHHfTdQs//+JQVxiSlNFDunLAPOomW4gycVnAHDi/KwLoyEJ4EjFgyQpXcBcY54C+IpmdAQNNmxavv8+C62sLyPEeVRGXTbelx72BF5BfqC16bpgB25lRnd6KucoKvuP0UaOdObT4CUkzEczNA3ItZheq2oxhKYUlMHmeNiK4ps3+7jXzFSN0W3g/jMgY5WSwS+i1BLcBrS4c6x+xrJpZGxDtgi1NpwSCAlls44rxG5vfEnxHozjvUFaw//0ApepC3HnUeodAAAAAElFTkSuQmCC",
    "NL": "iVBORw0KGgoAAAANSUhEUgAAACgAAAAbAgMAAABzfiX9AAAACVBMVEX///8hRouuHChfbmbQAAAAFUlEQVQY02NYBQcMtGLSAYTCAa2YAJQLWaccQRfwAAAAAElFTkSuQmCC",
    "SE": "iVBORw0KGgoAAAANSUhEUgAAACgAAAaZAgMAAAA+toT2AAAACVBMVEUAUpP+ywB/j0kXq4KkAAAAGklEQVQY02NgYGCYmsAAA7RmhsIBSUy6OhIASfMjv9uXrDcAAAAASUVORK5CYII=",
    "NO": "iVBORw0KGgoAAAANSUhEUgAAACgAAAAdBAMAAAAqZzNAAAAAJFBMVEUAIFv///+6DC+/x9bNSmS6wtKircPAIUHGN1T//v56iqmMmrWaaF9zAAAAO0lEQVQoz2NQAoHCAIbEJiU4YBh+ghMFQQAoKAgHkgzGYLCBYbExAjBQCLCaidV2FxBwBAq6IMDwC3kAfHpfnYepGtcAAAAASUVORK5CYII=",
    "DK": "iVBORw0KGgoAAAANSUhEUgAAACgAAAeBAMAAACs80HuAAAAElBMVEXIEC7////WTGPYV2zJFjPigZEAQ1emAAAAJ0lEQVQoz2NgAANHQWEGDDDsBZXAQFFQVAkBGASxAEoFsVo0gkMeAIyVE9snzfM0AAAAAElFTkSuQmCC",
    "FI": "iVBORw0KGgoAAAANSUhEUgAAACgAAAAYBAMAAAB6qqLzAAAAElBMVEW/ytoAL2z///8bRHw2W4sBL2zkHzVXAAAAKElEQVQY02NQAgFlQUERJQRgGISCYMAMFGRAAoKYQJR+glidNETCEwBPSDATCt0c6gAAAABJRU5ErkJggg==",
    "SG": "iVBORw0KGgoAAAANSUhEUgAAACgAAAAbCAMAAAA5zj1cAAAAPFBMVEXtKTnvRFL5srj3oajvPEryW2fuM0L////2k5vtKjr1hY30doH+6On2lJzzbXjwTlv6wcb7ztL82Nv/9/iW1qa7AAAAe0lEQVQ4y+3RORIDIQxE0Q9IaATMfv+7OnDgyINyu+NXqmo1TijOG3pSicB9DAWZwn6fAi3XCazDNoStPdx0HNRu12OHevRH2OxCSgWaPsJuA/DPD77BZCakkmrRSetimXQKeZtAv6wHl9nXrDUCA1uvSygrFswf/g58AZjBEs/aTMUHAAAAAElFTkSuQmCC",
}

def get_flag_image_from_CSDB(flag_code: Union[str, List[str]]):
    """
    Fetches the flag image for the given flag code (Mocked offline).
    Checks resources/flags/ directory first, falls back to embedded dictionary, then dummy transparent PNG.
    """
    codes = [flag_code] if isinstance(flag_code, str) else list(flag_code)
    # Split comma-separated string if it was joined
    expanded_codes = []
    for c in codes:
        if "," in c:
            expanded_codes.extend(c.split(","))
        else:
            expanded_codes.append(c)
            
    # Standard 32x32 transparent PNG base64 string to support 8px padding slicing
    dummy_png_base64 = "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAAGklEQVR4nO3BAQEAAACCIP+vbkhAAQAAAO8GECAAARlDNO4AAAAASUVORK5CYII="
    
    # Locate local flags directory: check both "flags" and "_flags_"
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    flags_dir = os.path.join(project_root, "resources", "flags")
    if not os.path.isdir(flags_dir):
        flags_dir = os.path.join(project_root, "resources", "_flags_")
    
    records = []
    for code in expanded_codes:
        code_clean = code.strip().upper()
        if not code_clean:
            continue
            
        flag_b64 = None
        
        # 1. Try reading from resources/flags/{code}.png or {code}.PNG
        if os.path.isdir(flags_dir):
            for ext in [".png", ".PNG"]:
                file_path = os.path.join(flags_dir, f"{code_clean}{ext}")
                if os.path.isfile(file_path):
                    try:
                        with open(file_path, "rb") as f:
                            flag_b64 = base64.b64encode(f.read()).decode("utf-8")
                        break
                    except Exception:
                        pass
                        
        # 2. Fall back to embedded dictionary
        if not flag_b64:
            flag_b64 = OFFLINE_FLAGS.get(code_clean, dummy_png_base64)
            
        records.append({
            "code": code_clean,
            "data": flag_b64
        })
        
    df = pd.DataFrame.from_records(records)
    if df.empty:
        df = pd.DataFrame(columns=["code", "data"])
    df = df.set_index("code")
    return df

#############################################################################
# FX Rates Fetchers (from BOI, ILS denominated)
#############################################################################

def get_fx_rates_boi_from_CSDB(
    denomination: Union[str, List[str]] = None,
    dates: Union[pd.Timestamp, List[pd.Timestamp]] = None,
    start_date: pd.Timestamp = None,
    end_date: pd.Timestamp = None,
    raise_on_error: bool = True,
) -> pd.DataFrame:
    """
    Fetch FX rates from Bank of Israel API.
    
    Args:
        denomination (Union[str, List[str]], optional): The currency denomination(s) to fetch. Defaults to None.
        dates (Union[pd.Timestamp, List[pd.Timestamp]], optional): The specific dates to fetch. Defaults to None.
        start_date (pd.Timestamp, optional): The start date for the data range. Defaults to None.
        end_date (pd.Timestamp, optional): The end date for the data range. Defaults to None.
        raise_on_error (bool, optional): Whether to raise an error on failure. Defaults to True.

    Returns:
        pd.DataFrame: FX rates table.
            index: pd.Timestamp (date)
            columns: str (denomination)
            values: float (FX rate)
    """

    # Prepare query parameters
    params = {
        "start_date": start_date.strftime("%Y-%m-%d") if isinstance(start_date, pd.Timestamp) else start_date,
        "end_date": end_date.strftime("%Y-%m-%d") if isinstance(end_date, pd.Timestamp) else end_date,
        "denomination": (
            denomination if isinstance(denomination, str) else ",".join(denomination) if denomination else None
        ),
        "dates": (
            dates.strftime("%Y-%m-%d")
            if isinstance(dates, pd.Timestamp)
            else ",".join([d.strftime("%Y-%m-%d") for d in dates]) if isinstance(dates, list) else dates
        ),
    }

    # Make API request
    response = requests.get(__BOI_FX_URL__, headers=HEADERS, params=params)

    if raise_on_error:
        response.raise_for_status()
    elif not response.ok:
        return None

    if response.status_code == 200:
        fx_data = response.json()
        print(f"✅ Successfully retrieved FX_BOI data for {denomination}!")

        df = pd.DataFrame.from_records(fx_data, index="id").astype(
            {"denomination": "string", "date": "datetime64[ns]", "exchange_rate": "float64"}
        )
        # Create pivot table
        df_pivot = df.pivot_table(index="date", columns="denomination", values="exchange_rate")
        return df_pivot
    else:
        print(f"❌ Failed to retrieve FX_BOI data: {response.status_code} - {response.text}")
        return None

#############################################################################
# FX Rates Fetchers (USD)
#############################################################################

def get_fx_rates_usd_from_CSDB(
    denomination: Union[str, List[str]] = None,
    dates: Union[pd.Timestamp, List[pd.Timestamp]] = None,
    start_date: pd.Timestamp = None,
    end_date: pd.Timestamp = None,
    raise_on_error: bool = True,
) -> pd.DataFrame:
    """
    Fetch FX rates from Bank of Israel API.
    
    Args:
        denomination (Union[str, List[str]], optional): The currency denomination(s) to fetch. Defaults to None.
        dates (Union[pd.Timestamp, List[pd.Timestamp]], optional): The specific dates to fetch. Defaults to None.
        start_date (pd.Timestamp, optional): The start date for the data range. Defaults to None.
        end_date (pd.Timestamp, optional): The end date for the data range. Defaults to None.
        raise_on_error (bool, optional): Whether to raise an error on failure. Defaults to True.

    Returns:
        pd.DataFrame: FX rates table.
            index: pd.Timestamp (date)
            columns: str (denomination)
            values: float (FX rate)
    """

    params = {
        "start_date": start_date.strftime("%Y-%m-%d") if isinstance(start_date, pd.Timestamp) else start_date,
        "end_date": end_date.strftime("%Y-%m-%d") if isinstance(end_date, pd.Timestamp) else end_date,
        "denomination": (
            denomination if isinstance(denomination, str) else ",".join(denomination) if denomination else None
        ),
        "dates": (
            dates.strftime("%Y-%m-%d")
            if isinstance(dates, pd.Timestamp)
            else ",".join([d.strftime("%Y-%m-%d") for d in dates]) if isinstance(dates, list) else dates
        ),
    }

    response = requests.get(__USD_FX_URL__, headers=HEADERS, params=params)

    if raise_on_error:
        response.raise_for_status()
    elif not response.ok:
        return None

    if response.status_code == 200:
        fx_data = response.json()
        print(f"✅ Successfully retrieved FX_USD data for {denomination}!")

        df = pd.DataFrame.from_records(fx_data, index="id").astype(
            {"denomination": "string", "date": "datetime64[ns]", "exchange_rate": "float64"}
        )
        # Create pivot table
        df_pivot = df.pivot_table(index="date", columns="denomination", values="exchange_rate")
        return df_pivot
    else:
        print(f"❌ Failed to retrieve FX_USD data: {response.status_code} - {response.text}")
        return None

##############################################################################
# RBIC Fetchers
##############################################################################

def get_RBIC_table_from_CSDB():

    """
    Fetch RBIC table from CSDB.

    Raises:
        ValueError: If the RBIC table data format is unexpected.
        Exception: If the request to the CSDB API fails.

    Returns:
        pd.DataFrame: The RBIC table data.
    """

    # Make API request
    response = requests.get(
        __RBIC_SECTORS_URL__,
        headers=HEADERS,
    )
    # Check response status
    if response.status_code == 200:
        rbic_data = response.json()

        # Check if data is a list or has a specific structure
        if isinstance(rbic_data["data"], list) and rbic_data:
            df = pd.DataFrame.from_records(rbic_data["data"], index="id")
            df = df[[
                "l1_name",
                "l1_description",
                "l2_name",
                "l2_description",
                "l3_name",
                "l3_description",
                "l4_name",
                "l4_description",
                "l5_name",
                "l5_description",
                "l6_name",
                "l6_description",
            ]]
            return df

        else:
            raise ValueError("Unexpected RBIC table data format")

    else:
        raise Exception(f"Failed to retrieve RBIC table data: {response.status_code} - {response.text}")        

def get_RBIC_map_from_CSDB():
    """
    Fetch RBIC map from CSDB.
    """
    response = requests.get(
        __RBIC_MAP_URL__,
        headers=HEADERS,
    )
    
    if response.status_code == 200:
        rbic_map_data = response.json()
        df = pd.DataFrame.from_records(rbic_map_data["data"], index="id").set_index("name", drop=True).T
        rbic_map = df.to_dict(orient='records')
       
        return rbic_map[0]

    else:
        return None
    
def get_comps_by_sector_from_CSDB(
    level_name: str = None,
    ticker: str = None,
    rank: int = None,
    lower_bound: int = None,
    upper_bound: int = None
):
    """
    Get RBIC components from the CSDB.
    """
    try:
        params = {
            "level_name": level_name,
            "ticker": ticker,
            "rank": rank,
            "lower_bound": lower_bound,
            "upper_bound": upper_bound
        }
    
        response = requests.get(
            __COMPS_SECTORS_URL__,
            headers=HEADERS,
            params=params
        )

        if response.status_code == 200:
            rbic_comps_data = response.json()
            try:
                df = pd.DataFrame.from_records(rbic_comps_data, index="id")

            except:
                df = pd.DataFrame()

            return df

        else:
            raise ValueError(f"❌ Failed to retrieve RBIC table data: {response.status_code}")


    except Exception as e:
        raise ValueError(f"Error in get_comps_by_sector_from_CSDB: {e}")

def get_comps_by_geography_from_CSDB(
    geo: str = None,
    ticker: str = None,
    lower_bound: int = None,
    upper_bound: int = None
):
    """
    Get RBIC components from the CSDB.
    """
    try:
        params = {
            "geo": geo,
            "ticker": ticker,
            "lower_bound": lower_bound,
            "upper_bound": upper_bound
        }
    
        response = requests.get(
            __COMPS_GEO_URL__,
            headers=HEADERS,
            params=params
        )

        if response.status_code == 200:
            rbic_comps_data = response.json()
            try:
                df = pd.DataFrame.from_records(rbic_comps_data, index="id")

            except:
                df = pd.DataFrame()

            return df

        else:
            raise ValueError(f"❌ Failed to retrieve RBIC table data: {response.status_code}")


    except Exception as e:
        raise ValueError(f"Error in get_RBIC_comps_by_geography_from_CSDB: {e}")

#############################################################################
# Tax Rates Fetchers
#############################################################################

def get_tax_rates_from_CSDB(
    country_codes: Union[str, List[str]] = None,
    countries: Union[str, List[str]] = None,
    years: Union[int, List[int]] = None,
    start_year: int = None,
    end_year: int = None
):
    """
    Fetch tax rates from CSDB (Mocked offline).
    """
    # Base mock list
    mock_data = [
        {"id": 1, "country": "United States", "code": "US", "year": 2020, "tax_rate": 21.0},
        {"id": 2, "country": "United States", "code": "US", "year": 2021, "tax_rate": 21.0},
        {"id": 3, "country": "United States", "code": "US", "year": 2022, "tax_rate": 21.0},
        {"id": 4, "country": "United States", "code": "US", "year": 2023, "tax_rate": 21.0},
        {"id": 5, "country": "United States", "code": "US", "year": 2024, "tax_rate": 21.0},
        {"id": 6, "country": "United States", "code": "US", "year": 2025, "tax_rate": 21.0},
        {"id": 7, "country": "United States", "code": "US", "year": 2026, "tax_rate": 21.0},
        {"id": 8, "country": "Israel", "code": "IL", "year": 2020, "tax_rate": 23.0},
        {"id": 9, "country": "Israel", "code": "IL", "year": 2021, "tax_rate": 23.0},
        {"id": 10, "country": "Israel", "code": "IL", "year": 2022, "tax_rate": 23.0},
        {"id": 11, "country": "Israel", "code": "IL", "year": 2023, "tax_rate": 23.0},
        {"id": 12, "country": "Israel", "code": "IL", "year": 2024, "tax_rate": 23.0},
        {"id": 13, "country": "Israel", "code": "IL", "year": 2025, "tax_rate": 23.0},
        {"id": 14, "country": "Israel", "code": "IL", "year": 2026, "tax_rate": 23.0},
        {"id": 15, "country": "United Kingdom", "code": "GB", "year": 2020, "tax_rate": 19.0},
        {"id": 16, "country": "United Kingdom", "code": "GB", "year": 2021, "tax_rate": 19.0},
        {"id": 17, "country": "United Kingdom", "code": "GB", "year": 2022, "tax_rate": 19.0},
        {"id": 18, "country": "United Kingdom", "code": "GB", "year": 2023, "tax_rate": 25.0},
        {"id": 19, "country": "United Kingdom", "code": "GB", "year": 2024, "tax_rate": 25.0},
        {"id": 20, "country": "United Kingdom", "code": "GB", "year": 2025, "tax_rate": 25.0},
        {"id": 21, "country": "United Kingdom", "code": "GB", "year": 2026, "tax_rate": 25.0},
    ]
    
    # If a specific country is requested and not present, add it dynamically to avoid crash
    if countries:
        req_countries = [countries] if isinstance(countries, str) else list(countries)
        known_countries = {item["country"].lower() for item in mock_data}
        for c in req_countries:
            if c and c.lower() not in known_countries:
                # Add default years 2020-2026
                for y in range(2020, 2027):
                    mock_data.append({
                        "id": len(mock_data) + 1,
                        "country": c,
                        "code": c[:2].upper() if c else "XX",
                        "year": y,
                        "tax_rate": 21.0
                    })
    
    df = pd.DataFrame.from_records(mock_data, index="id").astype({
        "country": str,
        "code": str,
        "year": "int64",
        "tax_rate": "float64"
    })
    
    # Apply filters if specified
    if country_codes:
        codes = [country_codes] if isinstance(country_codes, str) else list(country_codes)
        df = df[df["code"].isin(codes)]
    if countries:
        req_countries = [countries] if isinstance(countries, str) else list(countries)
        df = df[df["country"].isin(req_countries)]
    if years:
        req_years = [years] if isinstance(years, (int, float)) else list(years)
        df = df[df["year"].isin(req_years)]
    if start_year:
        df = df[df["year"] >= start_year]
    if end_year:
        df = df[df["year"] <= end_year]
        
    return df

##############################################################################
# CS Logo Fetcher
##############################################################################

def get_cs_logo_from_CSDB():
    """
    Fetch logo from CSDB.
    """
    response = requests.get(
        __CS_IMAGES_URL__,
        params={"name": "cs_logo_small"},
        headers=HEADERS,
    )

    if response.status_code == 200:
        logo_data = response.json()
        print(f"✅ Successfully retrieved logo_image data for cs_logo_small!")

        # Since we're only selecting the data column, the response should be just the base64 data
        if isinstance(logo_data, str):
            # The response is just the base64-encoded image data
            image_data_b64 = logo_data

        elif isinstance(logo_data, dict) and "data" in logo_data:
            # If it's still a dict with data key
            image_data_b64 = logo_data["data"]

        else:
            print(f"🔍 Unexpected response format: {type(logo_data)}")
            print(f"📝 Response: {logo_data}")
            image_data_b64 = None
            raise ValueError(f"Unexpected response format for logo_code: cs_logo_small")

        if image_data_b64:
            # Decode base64 to bytes
            image_bytes = base64.b64decode(image_data_b64)
            return image_bytes

    elif response.status_code == 404:
        print(f"❌ Logo image not found for code: cs_logo_small")
        print(f"📝 Error: {response.text}")
        raise FileNotFoundError(f"Logo image not found for code: cs_logo_small")
    else:
        print(f"❌ Failed to retrieve logo_image data: {response.status_code}")
        print(f"📝 Error: {response.text}")
        raise Exception(f"Failed to retrieve logo_image data: {response.status_code} - {response.text}")
    

def get_cs_logo(
    logo_data: str = __CS_LOGO_BINARY__
):
    image_bytes = logo_data
    return image_bytes
    
##############################################################################
# Comps Data Fetchers
##############################################################################    

def get_comps_data_from_CSDB(
    tickers: Union[str, List[str]] = None,
    countries: Union[str, List[str]] = None
):
    """Get company data from the CSDB.

    Args:
        tickers (Union[str, List[str]], optional): Ticker symbol(s) to filter by. Defaults to None.
        countries (Union[str, List[str]], optional): Country name(s) to filter by. Defaults to None.
    """

    if isinstance(tickers, list):
        tickers = ",".join(tickers)

    if isinstance(countries, list):
        countries = ",".join(countries)

    try:
        params = {
            "tickers": tickers,
            "countries": countries
        }

        response = requests.get(
            __COMPS_DATA_URL__,
            headers=HEADERS,
            params=params
        )

        if response.status_code == 200:
            comps_data = response.json()
            try:
                df = pd.DataFrame.from_records(comps_data, index="id")

            except:
                df = pd.DataFrame()

            return df

        else:
            raise ValueError(f"❌ Failed to retrieve company data: {response.status_code}")

    except Exception as e:
        raise ValueError(f"Error in get_comps_data_from_CSDB: {e}")

###############################################################################
# Size Premiums & ERP Fetchers
###############################################################################

def get_size_premiums_from_CSDB(
    decile: Union[str, List[str]] = None,
    year: Union[int, List[int]] = None,
):
    """
    Get size premiums data from the CSDB.

    Args:
        decile (Union[str, List[str]], optional): Decile(s) to filter by. Defaults to None.
        year (Union[int, List[int]], optional): Year(s) to filter by. Defaults to None.
    """

    if isinstance(decile, list):
        decile = ",".join(map(str, decile))

    elif isinstance(decile, int):
        decile = str(decile)

    if isinstance(year, list):
        year = ",".join(map(str, year))

    try:
        params = {
            "decile": decile,
            "year": year
        }

        response = requests.get(
            __SIZE_PREM_URL__,
            headers=HEADERS,
            params=params
        )

        if response.status_code == 200:
            size_premiums_data = response.json()
            try:
                df = pd.DataFrame.from_records(size_premiums_data, index="id").astype({
                    "decile": "string",
                    "year": "int64",
                    'low': 'float64',
                    'high': 'float64',
                    "premium": "float64"
                })

            except Exception as e:
                print(f"❌ Error processing size premiums data: {e}")
                df = pd.DataFrame()

            return df

        else:
            raise ValueError(f"❌ Failed to retrieve size premiums data: {response.status_code}")

    except Exception as e:
        raise ValueError(f"Error in get_size_premiums_from_CSDB: {e}")

def get_erp_from_CSDB(
    region: Union[str, List[str]] = None,
    year: Union[int, List[int]] = None,
):
    """
    Get ERP data from the CSDB.

    Args:
        region (Union[str, List[str]], optional): Region(s) to filter by. Defaults to None.
        year (Union[int, List[int]], optional): Year(s) to filter by. Defaults to None.
    """

    if isinstance(region, list):
        region = ",".join(map(str, region))

    elif isinstance(region, int):
        region = str(region)

    if isinstance(year, list):
        year = ",".join(map(str, year))

    try:
        params = {
            "region": region,
            "year": year
        }

        response = requests.get(
            __ERP_URL__,
            headers=HEADERS,
            params=params
        )

        if response.status_code == 200:
            erp_data = response.json()
            try:
                df = pd.DataFrame.from_records(erp_data, index="id").astype({
                    "region": "string",
                    "year": "int64",
                    "erp": "float64"
                })

            except Exception as e:
                print(f"❌ Error processing ERP data: {e}")
                df = pd.DataFrame()

            return df

        else:
            raise ValueError(f"❌ Failed to retrieve ERP data: {response.status_code}")

    except Exception as e:
        raise ValueError(f"Error in get_erp_from_CSDB: {e}")