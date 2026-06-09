"""
Coverage Analyzer Module

This module provides the CoverageAnalyzer class for analyzing tri-sector antenna
coverage, calculating interference patterns, and generating interference reports.
"""

import pandas as pd
from typing import List, Tuple, Dict
from haversine import haversine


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
