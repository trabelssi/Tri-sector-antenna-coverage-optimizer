"""
Test Suite for Demand Estimator

Tests the K-Means clustering-based demand level estimation and network zone flagging.
"""

import pytest
import pandas as pd
import numpy as np
from demand_estimator import estimate_demand_levels, _fallback_threshold_demand, flag_network_zones


class TestDemandEstimator:
    """Test cases for demand_estimator module."""

    @pytest.fixture
    def clustered_dataframe(self):
        """Create a DataFrame with clearly separated low/medium/high session counts."""
        # Clear separation: ~50, ~500, ~950 for easy cluster verification
        data = {
            "Site_Name": ["TOWER_A", "TOWER_A", "TOWER_B", "TOWER_B", 
                          "TOWER_C", "TOWER_C", "TOWER_D", "TOWER_D"],
            "Cell_name": ["A_1", "A_2", "B_1", "B_2", "C_1", "C_2", "D_1", "D_2"],
            "LAT": [35.5] * 8,
            "LON": [10.5] * 8,
            "Azimuth": [90] * 8,
            "type": ["urbaine"] * 8,
            "session_count": [50, 55, 500, 510, 950, 960, 45, 970],
        }
        return pd.DataFrame(data)

    @pytest.fixture
    def small_dataframe(self):
        """Create a DataFrame with fewer than 3 rows for fallback testing."""
        data = {
            "Site_Name": ["TOWER_A", "TOWER_B"],
            "Cell_name": ["A_1", "B_1"],
            "LAT": [35.5, 35.6],
            "LON": [10.5, 10.6],
            "Azimuth": [90, 210],
            "type": ["urbaine", "rurale"],
            "session_count": [600, 100],
        }
        return pd.DataFrame(data)

    def test_estimate_cluster_to_label_mapping(self, clustered_dataframe):
        """Test that cluster-to-label mapping is correct (smallest center = 'low')."""
        result_df = estimate_demand_levels(clustered_dataframe, seed=42)
        
        # Extract sessions by demand level
        low_sessions = result_df[result_df["demand_level"] == "low"]["session_count"]
        medium_sessions = result_df[result_df["demand_level"] == "medium"]["session_count"]
        high_sessions = result_df[result_df["demand_level"] == "high"]["session_count"]
        
        # Check that all low values are actually low
        assert low_sessions.max() < 100, "Low demand should be < 100"
        
        # Check that all medium values are in medium range
        assert medium_sessions.min() > 400, "Medium demand should be > 400"
        assert medium_sessions.max() < 600, "Medium demand should be < 600"
        
        # Check that all high values are actually high
        assert high_sessions.min() > 900, "High demand should be > 900"
        
        # Critical check: ordering is correct
        assert low_sessions.max() < medium_sessions.min()
        assert medium_sessions.max() < high_sessions.min()

    def test_estimate_fallback_for_small_dataset(self, small_dataframe):
        """Test that estimate_demand_levels uses fallback for datasets < 3 rows."""
        result_df = estimate_demand_levels(small_dataframe, seed=42)
        
        # Check demand_level column was added
        assert "demand_level" in result_df.columns
        
        # Check fallback threshold logic
        # 600 sessions should be "high" (>= 500)
        tower_a = result_df[result_df["Site_Name"] == "TOWER_A"]
        assert tower_a["demand_level"].iloc[0] == "high"
        
        # 100 sessions should be "low" (< 150)
        tower_b = result_df[result_df["Site_Name"] == "TOWER_B"]
        assert tower_b["demand_level"].iloc[0] == "low"

    def test_estimate_raises_if_missing_session_count(self):
        """Test that estimate_demand_levels raises ValueError if session_count missing."""
        df = pd.DataFrame({
            "Site_Name": ["TOWER_A", "TOWER_B", "TOWER_C"],
            "Cell_name": ["A_1", "B_1", "C_1"],
            "LAT": [35.5] * 3,
            "LON": [10.5] * 3,
            "Azimuth": [90] * 3,
            "type": ["urbaine"] * 3,
            # Missing session_count column
        })
        
        with pytest.raises(ValueError, match="must contain 'session_count' column"):
            estimate_demand_levels(df, seed=42)

    def test_estimate_reproducibility(self, clustered_dataframe):
        """Test that same seed produces same demand_level assignments."""
        seed = 123
        result1 = estimate_demand_levels(clustered_dataframe, seed=seed)
        result2 = estimate_demand_levels(clustered_dataframe, seed=seed)
        
        # Check demand levels are identical
        pd.testing.assert_series_equal(
            result1["demand_level"],
            result2["demand_level"],
            check_names=False
        )

    def test_flag_network_zones_all_recommendation_types(self):
        """Test that flag_network_zones produces all four recommendation categories."""
        # Create demand_df with different demand levels
        demand_df = pd.DataFrame({
            "Site_Name": ["TOWER_A", "TOWER_B", "TOWER_C", "TOWER_D"],
            "Cell_name": ["A_1", "B_1", "C_1", "D_1"],
            "LAT": [35.5] * 4,
            "LON": [10.5] * 4,
            "Azimuth": [90] * 4,
            "type": ["urbaine"] * 4,
            "session_count": [800, 750, 100, 300],
            "demand_level": ["high", "high", "low", "medium"],
        })
        
        # Create network_results deliberately for each recommendation case
        network_results = {
            # High demand + no overlap -> needs_more_coverage
            ("TOWER_A", "A_1"): {
                "directly_facing": [],
                "potential_overlap": [],
                "no_overlap": [("TOWER_X", "X_1", 90, 5.0, "rurale", 120)],
            },
            # High demand + overlap -> monitor_high_demand_area
            ("TOWER_B", "B_1"): {
                "directly_facing": [],
                "potential_overlap": [("TOWER_Y", "Y_1", 90, 3.0, "rurale", 60)],
                "no_overlap": [],
            },
            # Low demand + overlap -> candidate_for_coverage_reduction
            ("TOWER_C", "C_1"): {
                "directly_facing": [("TOWER_Z", "Z_1", 180, 2.0, "urbaine", 180)],
                "potential_overlap": [],
                "no_overlap": [],
            },
            # Medium demand -> no_action_needed
            ("TOWER_D", "D_1"): {
                "directly_facing": [],
                "potential_overlap": [],
                "no_overlap": [("TOWER_W", "W_1", 90, 4.0, "rurale", 90)],
            },
        }
        
        result = flag_network_zones(network_results, demand_df)
        
        # Extract recommendations
        recommendations = {zone["cell_name"]: zone["recommendation"] for zone in result}
        
        # Verify all four types are present
        assert recommendations["A_1"] == "needs_more_coverage"
        assert recommendations["B_1"] == "monitor_high_demand_area"
        assert recommendations["C_1"] == "candidate_for_coverage_reduction"
        assert recommendations["D_1"] == "no_action_needed"
        
        # Verify overlap counts are correct
        overlap_counts = {zone["cell_name"]: zone["overlap_count"] for zone in result}
        assert overlap_counts["A_1"] == 0  # No overlap
        assert overlap_counts["B_1"] == 1  # 1 potential_overlap
        assert overlap_counts["C_1"] == 1  # 1 directly_facing
        assert overlap_counts["D_1"] == 0  # No overlap

    def test_flag_network_zones_skips_missing_antenna(self):
        """Test that flag_network_zones skips antennas missing from demand_df without crashing."""
        # Demand data with only 2 antennas
        demand_df = pd.DataFrame({
            "Site_Name": ["TOWER_A", "TOWER_B"],
            "Cell_name": ["A_1", "B_1"],
            "LAT": [35.5] * 2,
            "LON": [10.5] * 2,
            "Azimuth": [90] * 2,
            "type": ["urbaine"] * 2,
            "session_count": [800, 100],
            "demand_level": ["high", "low"],
        })
        
        # Network results with 3 antennas (TOWER_C not in demand_df)
        network_results = {
            ("TOWER_A", "A_1"): {
                "directly_facing": [],
                "potential_overlap": [],
                "no_overlap": [],
            },
            ("TOWER_B", "B_1"): {
                "directly_facing": [],
                "potential_overlap": [],
                "no_overlap": [],
            },
            ("TOWER_C", "C_1"): {  # This one is missing from demand_df
                "directly_facing": [],
                "potential_overlap": [],
                "no_overlap": [],
            },
        }
        
        # Should not crash, just skip TOWER_C
        result = flag_network_zones(network_results, demand_df)
        
        # Should have results for only 2 antennas
        assert len(result) == 2
        
        # Verify the two present antennas are in results
        cell_names = {zone["cell_name"] for zone in result}
        assert "A_1" in cell_names
        assert "B_1" in cell_names
        assert "C_1" not in cell_names

    def test_fallback_threshold_boundaries(self):
        """Test _fallback_threshold_demand boundary conditions."""
        # Test boundary values
        assert _fallback_threshold_demand(0) == "low"
        assert _fallback_threshold_demand(149) == "low"
        assert _fallback_threshold_demand(150) == "medium"
        assert _fallback_threshold_demand(499) == "medium"
        assert _fallback_threshold_demand(500) == "high"
        assert _fallback_threshold_demand(1000) == "high"

    def test_estimate_immutability(self, clustered_dataframe):
        """Test that estimate_demand_levels doesn't mutate the input DataFrame."""
        original_columns = set(clustered_dataframe.columns)
        result_df = estimate_demand_levels(clustered_dataframe, seed=42)
        
        # Check original DataFrame is unchanged
        assert set(clustered_dataframe.columns) == original_columns
        assert "demand_level" not in clustered_dataframe.columns
        
        # Check result is a different object
        assert result_df is not clustered_dataframe


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
