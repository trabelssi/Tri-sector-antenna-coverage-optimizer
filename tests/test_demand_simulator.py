"""
Test Suite for Demand Simulator

Tests the simulated session-count generation and CSV loading functionality.
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from demand_simulator import simulate_session_counts, load_session_counts_from_csv


class TestDemandSimulator:
    """Test cases for demand_simulator module."""

    @pytest.fixture
    def sample_dataframe(self):
        """Create a sample DataFrame for testing."""
        data = {
            "Site_Name": ["TOWER_A", "TOWER_A", "TOWER_B", "TOWER_B"],
            "Cell_name": ["A_1", "A_2", "B_1", "B_2"],
            "LAT": [35.5, 35.5, 35.6, 35.6],
            "LON": [10.5, 10.5, 10.6, 10.6],
            "Azimuth": [90, 210, 270, 30],
            "type": ["urbaine", "urbaine", "rurale", "rurale"],
        }
        return pd.DataFrame(data)

    @pytest.fixture
    def large_sample_dataframe(self):
        """Create a larger DataFrame with 50+ rows of each type for statistical tests."""
        urban_rows = [
            {
                "Site_Name": f"TOWER_U{i}",
                "Cell_name": f"U{i}_1",
                "LAT": 35.5 + i * 0.01,
                "LON": 10.5 + i * 0.01,
                "Azimuth": 90,
                "type": "urbaine",
            }
            for i in range(60)
        ]
        rural_rows = [
            {
                "Site_Name": f"TOWER_R{i}",
                "Cell_name": f"R{i}_1",
                "LAT": 35.5 + i * 0.01,
                "LON": 10.5 + i * 0.01,
                "Azimuth": 90,
                "type": "rurale",
            }
            for i in range(60)
        ]
        return pd.DataFrame(urban_rows + rural_rows)

    def test_simulate_adds_session_count_column(self, sample_dataframe):
        """Test that simulate_session_counts adds session_count column with same row count."""
        result_df = simulate_session_counts(sample_dataframe, seed=42)
        
        # Check session_count column was added
        assert "session_count" in result_df.columns
        
        # Check row count is unchanged
        assert len(result_df) == len(sample_dataframe)
        
        # Check no NaN values
        assert result_df["session_count"].notna().all()

    def test_simulate_respects_bounds(self, sample_dataframe):
        """Test that simulated values are within [min_sessions, max_sessions] bounds."""
        min_val = 100
        max_val = 800
        result_df = simulate_session_counts(
            sample_dataframe, seed=42, min_sessions=min_val, max_sessions=max_val
        )
        
        # Check all values are within bounds
        assert (result_df["session_count"] >= min_val).all()
        assert (result_df["session_count"] <= max_val).all()

    def test_simulate_reproducibility(self, sample_dataframe):
        """Test that same seed produces identical results across two calls."""
        seed = 123
        result1 = simulate_session_counts(sample_dataframe, seed=seed)
        result2 = simulate_session_counts(sample_dataframe, seed=seed)
        
        # Check session counts are identical
        pd.testing.assert_series_equal(
            result1["session_count"], 
            result2["session_count"],
            check_names=False
        )

    def test_simulate_urban_higher_than_rural(self, large_sample_dataframe):
        """Test that urban antennas have higher mean session_count than rural ones."""
        result_df = simulate_session_counts(large_sample_dataframe, seed=42)
        
        urban_sessions = result_df[result_df["type"] == "urbaine"]["session_count"]
        rural_sessions = result_df[result_df["type"] == "rurale"]["session_count"]
        
        urban_mean = urban_sessions.mean()
        rural_mean = rural_sessions.mean()
        
        # Urban should have significantly higher mean
        # With 60 samples of each, this should be statistically clear
        assert urban_mean > rural_mean
        
        # Urban mean should be roughly around 600 (within reasonable margin)
        assert 500 < urban_mean < 700
        
        # Rural mean should be roughly around 150 (within reasonable margin)
        assert 50 < rural_mean < 250

    def test_load_csv_correct_merge_and_warnings(self, sample_dataframe, tmp_path):
        """Test that load_session_counts_from_csv merges correctly and warns on unmatched rows."""
        # Create test CSV with some matching and some non-matching rows
        csv_data = pd.DataFrame({
            "Site_Name": ["TOWER_A", "TOWER_B", "TOWER_Z"],  # TOWER_Z doesn't exist
            "Cell_name": ["A_1", "B_1", "Z_1"],
            "session_count": [750, 200, 999],
        })
        csv_path = tmp_path / "test_sessions.csv"
        csv_data.to_csv(csv_path, index=False)
        
        # Load session counts
        result_df = load_session_counts_from_csv(sample_dataframe, str(csv_path))
        
        # Check that matching rows have session counts
        tower_a1 = result_df[
            (result_df["Site_Name"] == "TOWER_A") & (result_df["Cell_name"] == "A_1")
        ]
        assert len(tower_a1) == 1
        assert tower_a1["session_count"].iloc[0] == 750
        
        tower_b1 = result_df[
            (result_df["Site_Name"] == "TOWER_B") & (result_df["Cell_name"] == "B_1")
        ]
        assert len(tower_b1) == 1
        assert tower_b1["session_count"].iloc[0] == 200
        
        # Check that non-matching rows in original df have NaN
        tower_a2 = result_df[
            (result_df["Site_Name"] == "TOWER_A") & (result_df["Cell_name"] == "A_2")
        ]
        assert len(tower_a2) == 1
        assert pd.isna(tower_a2["session_count"].iloc[0])

    def test_load_csv_raises_if_no_matches(self, sample_dataframe, tmp_path):
        """Test that load_session_counts_from_csv raises ValueError if no rows match."""
        # Create CSV with no matching antennas
        csv_data = pd.DataFrame({
            "Site_Name": ["TOWER_X", "TOWER_Y"],
            "Cell_name": ["X_1", "Y_1"],
            "session_count": [500, 600],
        })
        csv_path = tmp_path / "test_nomatch.csv"
        csv_data.to_csv(csv_path, index=False)
        
        # Should raise ValueError
        with pytest.raises(ValueError, match="No rows from CSV.*matched any antennas"):
            load_session_counts_from_csv(sample_dataframe, str(csv_path))

    def test_load_csv_missing_columns(self, sample_dataframe, tmp_path):
        """Test that load_session_counts_from_csv raises ValueError if CSV missing required columns."""
        # Create CSV missing session_count column
        csv_data = pd.DataFrame({
            "Site_Name": ["TOWER_A"],
            "Cell_name": ["A_1"],
            # Missing session_count column
        })
        csv_path = tmp_path / "test_bad.csv"
        csv_data.to_csv(csv_path, index=False)
        
        # Should raise ValueError
        with pytest.raises(ValueError, match="missing required columns"):
            load_session_counts_from_csv(sample_dataframe, str(csv_path))

    def test_simulate_immutability(self, sample_dataframe):
        """Test that simulate_session_counts doesn't mutate the input DataFrame."""
        original_columns = set(sample_dataframe.columns)
        result_df = simulate_session_counts(sample_dataframe, seed=42)
        
        # Check original DataFrame is unchanged
        assert set(sample_dataframe.columns) == original_columns
        assert "session_count" not in sample_dataframe.columns
        
        # Check result is a different object
        assert result_df is not sample_dataframe


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
