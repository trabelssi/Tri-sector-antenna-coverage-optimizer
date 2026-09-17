"""
Demand Simulator Module

Generates simulated connected-session counts per antenna, standing in for
real Tunisie Telecom network traffic data (not accessible for this project).
Kept separate from the demand estimation model (demand_estimator.py) so the
simulated data source can later be swapped for a real one without touching
the AI model code.
"""

import numpy as np
import pandas as pd
from pathlib import Path
from utils.logger import logger


def simulate_session_counts(
    df: pd.DataFrame, seed: int = 42, min_sessions: int = 0, max_sessions: int = 1000
) -> pd.DataFrame:
    """
    Add a simulated 'session_count' column to a copy of the given DataFrame,
    one value per antenna row.

    Urban antennas (type == "urbaine") are simulated with a higher mean
    session count than rural ones, so the simulated data has a realistic
    urban/rural demand split for the clustering step to find.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with at least a 'type' column (as produced by data_loader)
    seed : int
        Random seed, for reproducible simulated results across runs/tests
    min_sessions, max_sessions : int
        Clamp bounds for the simulated values

    Returns
    -------
    pd.DataFrame
        Copy of df with an added 'session_count' integer column
    """
    # Create a copy to avoid mutating the caller's DataFrame
    result_df = df.copy()
    
    # Create random number generator with seed for reproducibility
    rng = np.random.default_rng(seed)
    
    # Separate urban and rural antennas
    urban_mask = result_df["type"] == "urbaine"
    rural_mask = result_df["type"] == "rurale"
    
    n_urban = urban_mask.sum()
    n_rural = rural_mask.sum()
    
    # Generate session counts with different distributions
    # Urban: higher mean (600 ± 150)
    urban_sessions = rng.normal(loc=600, scale=150, size=n_urban)
    
    # Rural: lower mean (150 ± 80)
    rural_sessions = rng.normal(loc=150, scale=80, size=n_rural)
    
    # Clip to bounds and convert to integers
    urban_sessions = np.clip(urban_sessions, min_sessions, max_sessions).round().astype(int)
    rural_sessions = np.clip(rural_sessions, min_sessions, max_sessions).round().astype(int)
    
    # Assign to result DataFrame
    result_df.loc[urban_mask, "session_count"] = urban_sessions
    result_df.loc[rural_mask, "session_count"] = rural_sessions
    
    # Convert to integer type (in case pandas stored as float)
    result_df["session_count"] = result_df["session_count"].astype(int)
    
    # Log the simulation
    logger.info(f"Simulated session counts for {len(df)} antennas (seed={seed})")
    
    return result_df


def load_session_counts_from_csv(df: pd.DataFrame, csv_path: str) -> pd.DataFrame:
    """
    Alternative to simulate_session_counts(): merge real/manual session-count
    data from a CSV (columns: Site_Name, Cell_name, session_count) into a
    copy of df, for cases where the user wants to supply their own numbers
    instead of using the random simulation.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with Site_Name and Cell_name columns
    csv_path : str
        Path to CSV file with columns: Site_Name, Cell_name, session_count

    Returns
    -------
    pd.DataFrame
        Copy of df with 'session_count' column merged from CSV

    Raises
    ------
    ValueError
        If the CSV is missing required columns, or if any (Site_Name,
        Cell_name) pair in the CSV doesn't match a row in df (log a warning
        and skip unmatched rows rather than raising, unless the CSV matches
        nothing at all, which should raise ValueError).
    """
    # Load CSV
    try:
        csv_df = pd.read_csv(csv_path)
    except FileNotFoundError:
        raise ValueError(f"CSV file not found: {csv_path}")
    except Exception as e:
        raise ValueError(f"Error reading CSV file {csv_path}: {e}")
    
    # Check required columns
    required_cols = ["Site_Name", "Cell_name", "session_count"]
    missing_cols = [col for col in required_cols if col not in csv_df.columns]
    if missing_cols:
        raise ValueError(
            f"CSV file missing required columns: {missing_cols}. "
            f"Required columns: {required_cols}"
        )
    
    # Create a copy of the DataFrame
    result_df = df.copy()
    
    # Merge session counts from CSV
    # Use left join to keep all rows from df, and indicator to track matches
    merged = result_df.merge(
        csv_df[required_cols],
        on=["Site_Name", "Cell_name"],
        how="left",
        indicator=True
    )
    
    # Check how many rows from CSV actually matched
    matched_count = (merged["_merge"] == "both").sum()
    unmatched_csv_count = len(csv_df) - matched_count
    
    # Log warnings for unmatched CSV rows
    if unmatched_csv_count > 0:
        logger.warning(
            f"CSV contains {unmatched_csv_count} rows that don't match any "
            f"antenna in the DataFrame (skipped)"
        )
    
    # If nothing matched at all, raise an error
    if matched_count == 0:
        raise ValueError(
            f"No rows from CSV {csv_path} matched any antennas in DataFrame. "
            f"Check that Site_Name and Cell_name values match exactly."
        )
    
    # Drop the merge indicator column
    result_df = merged.drop(columns=["_merge"])
    
    # Log successful merge
    logger.info(
        f"Loaded session counts from {csv_path}: {matched_count} antennas matched"
    )
    
    return result_df
