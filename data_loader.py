"""
Data Loader Module

Loads tower and antenna data from Excel, CSV, or JSON files into a
validated pandas DataFrame, ready for use by CoverageAnalyzer.
"""

import pandas as pd
from pathlib import Path
from utils.logger import logger

# Columns every dataset must contain, matching CoverageAnalyzer's expectations
REQUIRED_COLUMNS = ["Site_Name", "Site_Code", "Cell_name", "LAT", "LON", "Azimuth", "type"]

# Column name variations that should be standardized
# Note: Only rename if the target column doesn't already exist
COLUMN_RENAME_MAP = {
    "Site Name": "Site_Name",  # Handle space vs underscore variation
}


def load_data(file_path: str) -> pd.DataFrame:
    """
    Load tower/antenna data from a file. Supports .xlsx/.xls, .csv, and .json.

    Dispatches to the correct format-specific loader based on file extension,
    then validates and cleans the result before returning it.

    Parameters
    ----------
    file_path : str
        Path to the data file (Excel, CSV, or JSON)

    Returns
    -------
    pd.DataFrame
        Cleaned, validated DataFrame with required columns

    Raises
    ------
    FileNotFoundError
        If the file does not exist
    ValueError
        If the file extension is unsupported, or required columns are missing
    Exception
        If the file cannot be parsed
    """
    file_path = Path(file_path)
    
    if not file_path.exists():
        raise FileNotFoundError(f"Data file not found: {file_path}")
    
    suffix = file_path.suffix.lower()
    
    try:
        if suffix in ['.xlsx', '.xls']:
            df = _load_excel(file_path)
        elif suffix == '.csv':
            df = _load_csv(file_path)
        elif suffix == '.json':
            df = _load_json(file_path)
        else:
            raise ValueError(f"Unsupported file type: {suffix}")
        
        logger.info(f"Successfully loaded data from: {file_path}")
        
        # Validate and clean the data
        df = validate_and_clean(df)
        
        return df
        
    except ValueError:
        # Re-raise ValueError (from unsupported file type or validation) as-is
        raise
    except Exception as e:
        raise Exception(f"Error reading {suffix} file: {e}")


def _load_excel(file_path: Path) -> pd.DataFrame:
    """
    Load data from an Excel file (.xlsx or .xls).

    Parameters
    ----------
    file_path : Path
        Path to the Excel file

    Returns
    -------
    pd.DataFrame
        Raw DataFrame from Excel file
    """
    return pd.read_excel(file_path)


def _load_csv(file_path: Path) -> pd.DataFrame:
    """
    Load data from a CSV file.

    Parameters
    ----------
    file_path : Path
        Path to the CSV file

    Returns
    -------
    pd.DataFrame
        Raw DataFrame from CSV file
    """
    return pd.read_csv(file_path)


def _load_json(file_path: Path) -> pd.DataFrame:
    """
    Load data from a JSON file.

    Expected JSON format is a list of records, e.g.:
    [
        {
            "Site_Name": "AMIRET_HOJJEJ",
            "Site_Code": "MON1321",
            "Cell_name": "Amiret_Hojjej_1",
            "LAT": 35.50301,
            "LON": 10.814571,
            "Azimuth": 90,
            "type": "urbaine"
        },
        ...
    ]

    Parameters
    ----------
    file_path : Path
        Path to the JSON file

    Returns
    -------
    pd.DataFrame
        Raw DataFrame from JSON file
    """
    return pd.read_json(file_path)


def validate_and_clean(df: pd.DataFrame) -> pd.DataFrame:
    """
    Validate required columns are present and clean the data:
    - Raise ValueError listing any missing required columns.
    - Drop rows with missing/null values in required columns (log a warning
      with the count of dropped rows).
    - Ensure LAT, LON, Azimuth are numeric (coerce, and drop rows that fail
      to convert, logging a warning with the count).
    - Ensure `type` values are lowercased and stripped of whitespace, matching
      the keys used in CoverageAnalyzer.RANGE_LIMITS ("urbaine", "rurale").
    - Log a summary: total rows kept, total towers (Site_Name.nunique()),
      matching the log format already used in main.py today.

    Parameters
    ----------
    df : pd.DataFrame
        Raw loaded DataFrame

    Returns
    -------
    pd.DataFrame
        Cleaned DataFrame safe to pass into CoverageAnalyzer
    """
    # Rename columns if needed to standardize naming
    df = df.rename(columns=COLUMN_RENAME_MAP)
    
    # Check for missing required columns
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {', '.join(missing_cols)}")
    
    initial_row_count = len(df)
    
    # Drop rows with null values in required columns
    df_before_null = len(df)
    df = df.dropna(subset=REQUIRED_COLUMNS)
    rows_dropped_null = df_before_null - len(df)
    if rows_dropped_null > 0:
        logger.warning(f"Dropped {rows_dropped_null} rows with missing/null values in required columns")
    
    # Ensure LAT, LON, Azimuth are numeric
    df_before_numeric = len(df)
    df['LAT'] = pd.to_numeric(df['LAT'], errors='coerce')
    df['LON'] = pd.to_numeric(df['LON'], errors='coerce')
    df['Azimuth'] = pd.to_numeric(df['Azimuth'], errors='coerce')
    
    # Drop rows where numeric conversion failed
    df = df.dropna(subset=['LAT', 'LON', 'Azimuth'])
    rows_dropped_numeric = df_before_numeric - len(df)
    if rows_dropped_numeric > 0:
        logger.warning(f"Dropped {rows_dropped_numeric} rows with non-numeric LAT, LON, or Azimuth values")
    
    # Lowercase and strip whitespace from type column
    df['type'] = df['type'].astype(str).str.strip().str.lower()
    
    # Log summary
    logger.info(f"Total rows: {len(df)}, Total towers: {df['Site_Name'].nunique()}")
    
    return df
