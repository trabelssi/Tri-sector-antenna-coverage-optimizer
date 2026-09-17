"""
Coverage Analyzer Module

This module provides the CoverageAnalyzer class for analyzing tri-sector antenna
coverage, calculating interference patterns, and generating interference reports.
"""

import time
import copy
import pandas as pd
from typing import List, Tuple, Dict
from haversine import haversine
from utils.logger import logger


class CoverageAnalyzer:
    """
    Analyzer for tri-sector antenna coverage and interference detection.

    This class provides methods to analyze coverage efficiency of tri-sector
    antennas, detect potential interference, and generate detailed reports on
    antenna relationships with nearby towers.

    Attributes
    ----------
    df : pd.DataFrame
        DataFrame containing tower and antenna data with columns:
        Site_Name, Cell_name, LAT, LON, Azimuth, type, Site_Code
    """

    # Range limits based on tower type (in kilometers)
    RANGE_LIMITS = {"urbaine": 15, "rurale": 30}

    # Azimuth thresholds for overlap detection
    DIRECTLY_FACING = 180  # Antennas facing each other
    OVERLAP_THRESHOLD = 120  # Maximum azimuth difference for overlap

    def __init__(self, dataframe: pd.DataFrame):
        """
        Initialize the CoverageAnalyzer with tower and antenna data.

        Parameters
        ----------
        dataframe : pd.DataFrame
            DataFrame containing tower data with required columns:
            Site_Name, Cell_name, LAT, LON, Azimuth, type, Site_Code
        """
        self.df = dataframe
        self.analysis_results = {
            "directly_facing": [],
            "potential_overlap": [],
            "no_overlap": [],
        }

    def get_tower_cells(self, tower_name: str) -> List[str]:
        """
        Get all cell names for a given tower.

        Parameters
        ----------
        tower_name : str
            Name of the tower (Site_Name)

        Returns
        -------
        List[str]
            List of cell names for the tower
        """
        tower_data = self.df[self.df["Site_Name"] == tower_name]
        if tower_data.empty:
            return []
        return tower_data["Cell_name"].unique().tolist()

    def get_tower_info(self, tower_name: str) -> Dict:
        """
        Get detailed information about a tower.

        Parameters
        ----------
        tower_name : str
            Name of the tower (Site_Name)

        Returns
        -------
        Dict
            Dictionary containing tower information (Site_Code, num_cells, etc.)
        """
        tower_data = self.df[self.df["Site_Name"] == tower_name]
        if tower_data.empty:
            return {}

        return {
            "Site_Name": tower_name,
            "Site_Code": tower_data["Site_Code"].iloc[0],
            "num_cells": tower_data["Cell_name"].nunique(),
            "latitude": tower_data["LAT"].iloc[0],
            "longitude": tower_data["LON"].iloc[0],
            "cells": tower_data["Cell_name"].unique().tolist(),
        }

    def get_antenna_info(self, tower_name: str, cell_name: str) -> Dict:
        """
        Get detailed information about a specific antenna (cell).

        Parameters
        ----------
        tower_name : str
            Name of the tower (Site_Name)
        cell_name : str
            Name of the cell (antenna)

        Returns
        -------
        Dict
            Dictionary containing antenna information
        """
        antenna_data = self.df[
            (self.df["Site_Name"] == tower_name) & (self.df["Cell_name"] == cell_name)
        ]
        if antenna_data.empty:
            return {}

        row = antenna_data.iloc[0]
        return {
            "tower_name": tower_name,
            "cell_name": cell_name,
            "latitude": row["LAT"],
            "longitude": row["LON"],
            "azimuth": row["Azimuth"],
            "type": row["type"],
            "site_code": row["Site_Code"],
        }

    def _calculate_azimuth_difference(self, azimuth1: float, azimuth2: float) -> float:
        """
        Calculate the minimum angle difference between two azimuths.

        Parameters
        ----------
        azimuth1 : float
            First azimuth angle (0-360 degrees)
        azimuth2 : float
            Second azimuth angle (0-360 degrees)

        Returns
        -------
        float
            Minimum angle difference (0-180 degrees)
        """
        difference = abs(azimuth1 - azimuth2)
        if difference > 180:
            difference = 360 - difference
        return difference

    def _classify_interference(
        self, azimuth_diff: float
    ) -> str:
        """
        Classify interference type based on azimuth difference.

        Parameters
        ----------
        azimuth_diff : float
            Azimuth difference in degrees

        Returns
        -------
        str
            Classification: 'directly_facing', 'potential_overlap', or 'no_overlap'
        """
        if azimuth_diff == self.DIRECTLY_FACING:
            return "directly_facing"
        elif azimuth_diff <= self.OVERLAP_THRESHOLD:
            return "potential_overlap"
        else:
            return "no_overlap"

    def analyze(
        self, tower_name: str, cell_name: str
    ) -> Dict[str, List[Tuple]]:
        """
        Analyze interference for a specific antenna with nearby antennas.

        This method calculates distances to all nearby towers, determines
        the coverage range based on tower type, and classifies interference
        relationships based on azimuth differences.

        Parameters
        ----------
        tower_name : str
            Name of the tower (Site_Name)
        cell_name : str
            Name of the cell/antenna (Cell_name)

        Returns
        -------
        Dict[str, List[Tuple]]
            Dictionary with three lists (directly_facing, potential_overlap,
            no_overlap), each containing tuples of interference details
        """
        # Reset analysis results
        self.analysis_results = {
            "directly_facing": [],
            "potential_overlap": [],
            "no_overlap": [],
        }

        # Get antenna info
        antenna_info = self.get_antenna_info(tower_name, cell_name)
        if not antenna_info:
            return self.analysis_results

        selected_lat = antenna_info["latitude"]
        selected_lon = antenna_info["longitude"]
        selected_azimuth = antenna_info["azimuth"]
        tower_type = antenna_info["type"].lower()

        # Input validation
        if not (-90 <= selected_lat <= 90):
            raise ValueError(
                f"Invalid latitude: {selected_lat}. "
                f"Latitude must be between -90 and 90 degrees."
            )
        if not (-180 <= selected_lon <= 180):
            raise ValueError(
                f"Invalid longitude: {selected_lon}. "
                f"Longitude must be between -180 and 180 degrees."
            )
        if not (0 <= selected_azimuth <= 360):
            raise ValueError(
                f"Invalid azimuth: {selected_azimuth}. "
                f"Azimuth must be between 0 and 360 degrees."
            )

        # Get range limit based on tower type
        range_limit = self.RANGE_LIMITS.get(tower_type, 30)

        # Find nearby towers within range
        nearby_antennas = []
        for idx, row in self.df.iterrows():
            if row["Site_Name"] != tower_name:
                distance = haversine(
                    selected_lat, selected_lon, row["LAT"], row["LON"]
                )
                if distance <= range_limit:
                    nearby_antennas.append(
                        {
                            "tower_name": row["Site_Name"],
                            "cell_name": row["Cell_name"],
                            "azimuth": row["Azimuth"],
                            "distance": distance,
                            "type": row["type"],
                            "latitude": row["LAT"],
                            "longitude": row["LON"],
                        }
                    )

        # Sort by distance
        nearby_antennas.sort(key=lambda x: x["distance"])

        # Classify each antenna's relationship
        for nearby in nearby_antennas:
            azimuth_diff = self._calculate_azimuth_difference(
                selected_azimuth, nearby["azimuth"]
            )
            classification = self._classify_interference(azimuth_diff)

            report_tuple = (
                nearby["tower_name"],
                nearby["cell_name"],
                nearby["azimuth"],
                nearby["distance"],
                nearby["type"],
                azimuth_diff,
            )

            self.analysis_results[classification].append(report_tuple)

        return self.analysis_results

    def get_overlap(self, tower_name: str, cell_name: str) -> List[Tuple]:
        """
        Get list of antennas with potential overlap.

        Parameters
        ----------
        tower_name : str
            Name of the tower (Site_Name)
        cell_name : str
            Name of the cell/antenna (Cell_name)

        Returns
        -------
        List[Tuple]
            List of tuples containing overlap information
        """
        self.analyze(tower_name, cell_name)
        return self.analysis_results["potential_overlap"]

    def generate_report(self, tower_name: str, cell_name: str) -> str:
        """
        Generate a detailed interference report for a specific antenna.

        Parameters
        ----------
        tower_name : str
            Name of the tower (Site_Name)
        cell_name : str
            Name of the cell/antenna (Cell_name)

        Returns
        -------
        str
            Formatted interference report as a string
        """
        self.analyze(tower_name, cell_name)

        report = []
        antenna_info = self.get_antenna_info(tower_name, cell_name)

        if not antenna_info:
            return "Antenna not found."

        # Header
        report.append("=" * 80)
        report.append("INTERFERENCE REPORT FOR ANTENNA COVERAGE ANALYSIS")
        report.append("=" * 80)
        report.append(
            f"\nSelected Tower: {tower_name}, LAT: {antenna_info['latitude']}, "
            f"LON: {antenna_info['longitude']}, Azimuth: {antenna_info['azimuth']}, "
            f"Type: {antenna_info['type']}"
        )
        report.append(f"Cell Name: {cell_name}\n")

        # Directly Facing
        report.append("\n--- Directly Facing ---")
        if self.analysis_results["directly_facing"]:
            for details in self.analysis_results["directly_facing"]:
                (
                    tower,
                    cell,
                    azimuth,
                    distance,
                    tower_type,
                    azimuth_diff,
                ) = details
                report.append(
                    f"Nearby Tower: {tower}, Antenna: {cell}, Azimuth: {azimuth}, "
                    f"Distance: {distance:.2f} km, Type: {tower_type}, Status: Directly Facing"
                )
        else:
            report.append("No directly facing antennas found.")

        # Potential Overlap
        report.append("\n--- Aligned with Potential Overlap ---")
        if self.analysis_results["potential_overlap"]:
            for details in self.analysis_results["potential_overlap"]:
                (
                    tower,
                    cell,
                    azimuth,
                    distance,
                    tower_type,
                    azimuth_diff,
                ) = details
                report.append(
                    f"Nearby Tower: {tower}, Antenna: {cell}, Azimuth: {azimuth}, "
                    f"Distance: {distance:.2f} km, Type: {tower_type}, Status: Aligned with Potential Overlap"
                )
        else:
            report.append("No overlapping antennas found.")

        # No Overlap
        report.append("\n--- No Significant Overlap ---")
        if self.analysis_results["no_overlap"]:
            for details in self.analysis_results["no_overlap"]:
                (
                    tower,
                    cell,
                    azimuth,
                    distance,
                    tower_type,
                    azimuth_diff,
                ) = details
                report.append(
                    f"Nearby Tower: {tower}, Antenna: {cell}, Azimuth: {azimuth}, "
                    f"Distance: {distance:.2f} km, Type: {tower_type}, Status: No Significant Overlap"
                )
        else:
            report.append("No non-overlapping antennas found.")

        report.append("\n" + "=" * 80)

        return "\n".join(report)

    def analyze_network(self) -> Dict[Tuple[str, str], Dict[str, List[Tuple]]]:
        """
        Run interference analysis for every antenna in the dataset.

        This reuses analyze() for each unique (Site_Name, Cell_name) pair in
        self.df, so classification logic is identical to single-antenna
        analysis — this method only adds network-wide iteration.

        Returns
        -------
        Dict[Tuple[str, str], Dict[str, List[Tuple]]]
            Mapping of (tower_name, cell_name) -> that antenna's analysis_results
            dict (same shape as self.analysis_results: directly_facing,
            potential_overlap, no_overlap lists).
        """
        # Get unique antennas
        unique_antennas = self.df[["Site_Name", "Cell_name"]].drop_duplicates()
        total_antennas = len(unique_antennas)
        
        logger.info(f"Starting network-wide analysis for {total_antennas} antennas...")
        
        # Track timing
        start_time = time.time()
        
        # Store results for each antenna
        network_results = {}
        
        # Iterate over each unique antenna
        for idx, row in unique_antennas.iterrows():
            tower_name = row["Site_Name"]
            cell_name = row["Cell_name"]
            
            # Run analysis for this antenna
            self.analyze(tower_name, cell_name)
            
            # CRITICAL: Make a deep copy of analysis_results before the next
            # analyze() call resets it. If we don't copy, all entries will
            # end up pointing to the same dict (the final one).
            network_results[(tower_name, cell_name)] = {
                "directly_facing": copy.deepcopy(self.analysis_results["directly_facing"]),
                "potential_overlap": copy.deepcopy(self.analysis_results["potential_overlap"]),
                "no_overlap": copy.deepcopy(self.analysis_results["no_overlap"]),
            }
        
        # Calculate elapsed time
        elapsed_time = time.time() - start_time
        
        logger.info(
            f"Network analysis complete: {total_antennas} antennas processed "
            f"in {elapsed_time:.2f} seconds ({elapsed_time/total_antennas*1000:.1f} ms per antenna)"
        )
        
        return network_results

    def summarize_network_overlap(self, network_results: Dict[Tuple[str, str], Dict[str, List[Tuple]]]) -> Dict[str, int]:
        """
        Produce simple aggregate counts from a network_results dict returned by
        analyze_network().

        Parameters
        ----------
        network_results : Dict[Tuple[str, str], Dict[str, List[Tuple]]]
            The dictionary returned by analyze_network(), mapping each
            (tower_name, cell_name) to its analysis results.

        Returns
        -------
        Dict[str, int]
            {
                "total_antennas_analyzed": int,
                "antennas_with_directly_facing": int,   # count of antennas that have >=1 directly_facing entry
                "antennas_with_potential_overlap": int, # count of antennas that have >=1 potential_overlap entry
                "antennas_with_no_overlap_only": int,   # antennas with zero directly_facing and zero potential_overlap
            }
        """
        total_antennas = len(network_results)
        antennas_with_directly_facing = 0
        antennas_with_potential_overlap = 0
        antennas_with_no_overlap_only = 0
        
        for (tower_name, cell_name), results in network_results.items():
            has_directly_facing = len(results["directly_facing"]) > 0
            has_potential_overlap = len(results["potential_overlap"]) > 0
            
            if has_directly_facing:
                antennas_with_directly_facing += 1
            
            if has_potential_overlap:
                antennas_with_potential_overlap += 1
            
            # No overlap only if neither directly_facing nor potential_overlap
            if not has_directly_facing and not has_potential_overlap:
                antennas_with_no_overlap_only += 1
        
        return {
            "total_antennas_analyzed": total_antennas,
            "antennas_with_directly_facing": antennas_with_directly_facing,
            "antennas_with_potential_overlap": antennas_with_potential_overlap,
            "antennas_with_no_overlap_only": antennas_with_no_overlap_only,
        }

    def update_azimuth(self, tower_name: str, cell_name: str, new_azimuth: float) -> bool:
        """
        Update the azimuth of a specific antenna in-place in self.df, so that
        subsequent analyze()/analyze_network() calls use the new value.

        Parameters
        ----------
        tower_name : str
            Name of the tower (Site_Name)
        cell_name : str
            Name of the cell/antenna (Cell_name)
        new_azimuth : float
            New azimuth value (0-360 degrees)

        Returns
        -------
        bool
            True if a matching row was found and updated, False if no antenna
            matched tower_name/cell_name (nothing was changed).

        Raises
        ------
        ValueError
            If new_azimuth is not in the 0-360 range.
        """
        # Validate azimuth range (same style as analyze())
        if not (0 <= new_azimuth <= 360):
            raise ValueError(
                f"Invalid azimuth: {new_azimuth}. "
                f"Azimuth must be between 0 and 360 degrees."
            )
        
        # Locate the row using boolean mask
        mask = (self.df["Site_Name"] == tower_name) & (self.df["Cell_name"] == cell_name)
        matching_rows = self.df[mask]
        
        # If no match found, log warning and return False
        if matching_rows.empty:
            logger.warning(
                f"update_azimuth: no antenna found for {tower_name}/{cell_name}, ignoring update"
            )
            return False
        
        # Capture old azimuth value for logging
        old_azimuth = matching_rows["Azimuth"].iloc[0]
        
        # Update the azimuth using .loc with the boolean mask
        # Cast to float to avoid pandas FutureWarning about incompatible dtypes
        self.df.loc[mask, "Azimuth"] = float(new_azimuth)
        
        # Log the update
        logger.info(
            f"Updated azimuth for {tower_name}/{cell_name}: {old_azimuth} -> {new_azimuth}"
        )
        
        return True
