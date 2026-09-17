"""
Demand Estimator Module

Uses K-Means clustering (unsupervised machine learning) to group antennas
into low/medium/high demand tiers based on session-count data, and combines
demand level with coverage overlap results to flag zones that may need
more capacity or are candidates for coverage reduction.
"""

import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from typing import Dict, Tuple, List
from utils.logger import logger

DEMAND_LEVELS = ["low", "medium", "high"]


def estimate_demand_levels(df: pd.DataFrame, seed: int = 42) -> pd.DataFrame:
    """
    Cluster antennas into low/medium/high demand tiers using K-Means on
    their 'session_count' column.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain a 'session_count' column (see demand_simulator.py)
    seed : int
        Random state for KMeans, for reproducible cluster assignment

    Returns
    -------
    pd.DataFrame
        Copy of df with an added 'demand_level' column (values: "low",
        "medium", "high")

    Raises
    ------
    ValueError
        If 'session_count' column is missing, or if df has fewer than 3
        rows (K-Means with 3 clusters needs at least 3 points) — in that
        case, log a warning and fall back to a simple fixed-threshold rule
        instead of raising, since tiny datasets (e.g. in unit tests) are a
        legitimate case to support gracefully.
    """
    # Validate session_count column exists
    if "session_count" not in df.columns:
        raise ValueError(
            "DataFrame must contain 'session_count' column. "
            "Use demand_simulator.simulate_session_counts() or "
            "demand_simulator.load_session_counts_from_csv() first."
        )
    
    # Create a copy to avoid mutating the caller's DataFrame
    result_df = df.copy()
    
    # Check if we have enough data for K-Means (need at least 3 points for 3 clusters)
    if len(result_df) < 3:
        logger.warning(
            "Fewer than 3 antennas — falling back to fixed-threshold demand "
            "estimation instead of K-Means"
        )
        # Apply fallback threshold method row-by-row
        result_df["demand_level"] = result_df["session_count"].apply(_fallback_threshold_demand)
        return result_df
    
    # Fit K-Means clustering on session counts
    # Need to reshape to 2D array as required by scikit-learn
    X = result_df[["session_count"]].values
    
    kmeans = KMeans(n_clusters=3, random_state=seed, n_init=10)
    cluster_labels = kmeans.fit_predict(X)
    
    # CRITICAL: Map cluster indices to demand levels based on cluster centers
    # The cluster indices (0, 1, 2) are arbitrary - we need to map them based
    # on the actual session count values in each cluster
    cluster_centers = kmeans.cluster_centers_.flatten()  # Shape: (3,)
    
    # Sort centers and get the mapping: smallest center = "low", largest = "high"
    sorted_indices = np.argsort(cluster_centers)  # Indices that would sort the centers
    
    # Create mapping: cluster_index -> demand_level
    # sorted_indices[0] is the cluster with smallest center -> "low"
    # sorted_indices[1] is the cluster with middle center -> "medium"
    # sorted_indices[2] is the cluster with largest center -> "high"
    cluster_to_demand = {
        sorted_indices[0]: "low",
        sorted_indices[1]: "medium",
        sorted_indices[2]: "high",
    }
    
    # Apply the mapping to convert cluster labels to demand levels
    result_df["demand_level"] = pd.Series(cluster_labels).map(cluster_to_demand).values
    
    # Log the distribution for sanity check
    demand_counts = result_df["demand_level"].value_counts().to_dict()
    logger.info(f"Estimated demand levels: {demand_counts}")
    
    return result_df


def _fallback_threshold_demand(session_count: int) -> str:
    """
    Simple fallback used only when there isn't enough data for K-Means
    (fewer than 3 rows). Not the primary method — see module docstring.
    
    Parameters
    ----------
    session_count : int
        Number of connected sessions for an antenna
    
    Returns
    -------
    str
        Demand level: "low", "medium", or "high"
    """
    if session_count >= 500:
        return "high"
    elif session_count >= 150:
        return "medium"
    return "low"


def flag_network_zones(
    network_results: Dict[Tuple[str, str], Dict[str, List[Tuple]]],
    demand_df: pd.DataFrame,
) -> List[Dict]:
    """
    Combine overlap analysis (from CoverageAnalyzer.analyze_network()) with
    demand levels (from estimate_demand_levels()) to flag actionable zones.

    Parameters
    ----------
    network_results : dict
        Output of CoverageAnalyzer.analyze_network() — keyed by
        (tower_name, cell_name), each value is that antenna's
        analysis_results dict (directly_facing/potential_overlap/no_overlap
        lists).
    demand_df : pd.DataFrame
        Output of estimate_demand_levels() — must contain Site_Name,
        Cell_name, session_count, demand_level columns.

    Returns
    -------
    List[Dict]
        One entry per antenna, each:
        {
            "tower_name": str,
            "cell_name": str,
            "demand_level": str,
            "session_count": int,
            "overlap_count": int,       # len(potential_overlap) + len(directly_facing)
            "recommendation": str,      # one of the four values below
        }

        recommendation logic:
        - "high" demand + overlap_count == 0             -> "needs_more_coverage"
        - "high" demand + overlap_count > 0               -> "monitor_high_demand_area"
        - "low" demand + overlap_count > 0                -> "candidate_for_coverage_reduction"
        - everything else ("medium" demand, or "low" with
          no overlap)                                      -> "no_action_needed"
    """
    flagged_zones = []
    recommendation_counts = {
        "needs_more_coverage": 0,
        "monitor_high_demand_area": 0,
        "candidate_for_coverage_reduction": 0,
        "no_action_needed": 0,
    }
    
    # Process each antenna from network_results
    for (tower_name, cell_name), results in network_results.items():
        # Look up demand information for this antenna
        matching_rows = demand_df[
            (demand_df["Site_Name"] == tower_name) & 
            (demand_df["Cell_name"] == cell_name)
        ]
        
        if matching_rows.empty:
            logger.warning(
                f"No demand data found for {tower_name}/{cell_name} — skipping"
            )
            continue
        
        row = matching_rows.iloc[0]
        demand_level = row["demand_level"]
        session_count = int(row["session_count"])
        
        # Calculate overlap count
        overlap_count = (
            len(results["potential_overlap"]) + 
            len(results["directly_facing"])
        )
        
        # Apply recommendation logic
        if demand_level == "high" and overlap_count == 0:
            recommendation = "needs_more_coverage"
        elif demand_level == "high" and overlap_count > 0:
            recommendation = "monitor_high_demand_area"
        elif demand_level == "low" and overlap_count > 0:
            recommendation = "candidate_for_coverage_reduction"
        else:
            # Medium demand, or low demand with no overlap
            recommendation = "no_action_needed"
        
        # Add to results
        flagged_zones.append({
            "tower_name": tower_name,
            "cell_name": cell_name,
            "demand_level": demand_level,
            "session_count": session_count,
            "overlap_count": overlap_count,
            "recommendation": recommendation,
        })
        
        # Track counts for summary
        recommendation_counts[recommendation] += 1
    
    # Log summary
    logger.info(
        f"Network zone analysis complete: {len(flagged_zones)} antennas analyzed"
    )
    logger.info(f"Recommendations: {recommendation_counts}")
    
    return flagged_zones
