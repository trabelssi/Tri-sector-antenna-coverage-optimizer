"""
Test Suite for Coverage Analyzer

Tests the CoverageAnalyzer class including azimuth classification logic
and interference detection.
"""

import pytest
import pandas as pd
from coverage_analyzer import CoverageAnalyzer


class TestCoverageAnalyzer:
    """Test cases for CoverageAnalyzer class."""

    @pytest.fixture
    def sample_dataframe(self):
        """Create a sample DataFrame for testing."""
        data = {
            "Site_Name": [
                "TOWER_A", "TOWER_A", "TOWER_A",
                "TOWER_B", "TOWER_B", "TOWER_B",
                "TOWER_C", "TOWER_C", "TOWER_C",
            ],
            "Site_Code": [
                "MON001", "MON001", "MON001",
                "MON002", "MON002", "MON002",
                "MON003", "MON003", "MON003",
            ],
            "Cell_name": [
                "TOWER_A_1", "TOWER_A_2", "TOWER_A_3",
                "TOWER_B_1", "TOWER_B_2", "TOWER_B_3",
                "TOWER_C_1", "TOWER_C_2", "TOWER_C_3",
            ],
            "LAT": [
                35.5030, 35.5030, 35.5030,
                35.5100, 35.5100, 35.5100,
                35.5200, 35.5200, 35.5200,
            ],
            "LON": [
                10.8145, 10.8145, 10.8145,
                10.8200, 10.8200, 10.8200,
                10.8300, 10.8300, 10.8300,
            ],
            "Azimuth": [90, 210, 330, 270, 30, 150, 0, 120, 240],
            "type": ["rurale", "rurale", "rurale", "urbaine", "urbaine", "urbaine", "rurale", "rurale", "rurale"],
        }
        return pd.DataFrame(data)

    def test_analyzer_initialization(self, sample_dataframe):
        """Test CoverageAnalyzer initialization."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        assert analyzer.df is not None
        assert len(analyzer.df) == 9

    def test_get_tower_cells(self, sample_dataframe):
        """Test retrieving cells for a tower."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        cells = analyzer.get_tower_cells("TOWER_A")
        
        assert len(cells) == 3
        assert "TOWER_A_1" in cells
        assert "TOWER_A_2" in cells
        assert "TOWER_A_3" in cells

    def test_get_tower_info(self, sample_dataframe):
        """Test retrieving tower information."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        info = analyzer.get_tower_info("TOWER_A")
        
        assert info["Site_Name"] == "TOWER_A"
        assert info["Site_Code"] == "MON001"
        assert info["num_cells"] == 3
        assert abs(info["latitude"] - 35.5030) < 0.0001
        assert abs(info["longitude"] - 10.8145) < 0.0001

    def test_get_antenna_info(self, sample_dataframe):
        """Test retrieving specific antenna information."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        info = analyzer.get_antenna_info("TOWER_A", "TOWER_A_1")
        
        assert info["tower_name"] == "TOWER_A"
        assert info["cell_name"] == "TOWER_A_1"
        assert info["azimuth"] == 90
        assert info["type"] == "rurale"

    def test_azimuth_difference_calculation(self, sample_dataframe):
        """Test azimuth difference calculation."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # Test normal cases
        diff_90_270 = analyzer._calculate_azimuth_difference(90, 270)
        assert diff_90_270 == 180, "90° to 270° should be 180°"
        
        diff_10_350 = analyzer._calculate_azimuth_difference(10, 350)
        assert diff_10_350 == 20, "10° to 350° should be 20°"
        
        diff_0_180 = analyzer._calculate_azimuth_difference(0, 180)
        assert diff_0_180 == 180, "0° to 180° should be 180°"

    def test_classification_directly_facing(self, sample_dataframe):
        """Test classification of directly facing antennas."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # 180° difference should be DIRECTLY_FACING
        classification = analyzer._classify_interference(180)
        assert classification == "directly_facing"

    def test_classification_potential_overlap(self, sample_dataframe):
        """Test classification of potentially overlapping antennas."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # ≤120° should be POTENTIAL_OVERLAP
        for angle in [60, 90, 100, 120]:
            classification = analyzer._classify_interference(angle)
            assert classification == "potential_overlap", f"Angle {angle}° should be potential_overlap"

    def test_classification_no_overlap(self, sample_dataframe):
        """Test classification of non-overlapping antennas."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # >120° and <180° should be NO_OVERLAP
        for angle in [121, 140, 170, 179]:
            classification = analyzer._classify_interference(angle)
            assert classification == "no_overlap", f"Angle {angle}° should be no_overlap"

    def test_get_tower_info_not_found(self, sample_dataframe):
        """Test getting info for non-existent tower."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        info = analyzer.get_tower_info("NONEXISTENT")
        
        assert info == {}, "Should return empty dict for non-existent tower"

    def test_get_antenna_info_not_found(self, sample_dataframe):
        """Test getting info for non-existent antenna."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        info = analyzer.get_antenna_info("TOWER_A", "NONEXISTENT")
        
        assert info == {}, "Should return empty dict for non-existent antenna"

    def test_input_validation_invalid_latitude(self, sample_dataframe):
        """Test that invalid latitude raises ValueError."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # Modify data to have invalid latitude
        analyzer.df.loc[0, "LAT"] = 95.0  # Invalid latitude > 90
        
        with pytest.raises(ValueError, match="Invalid latitude"):
            analyzer.analyze("TOWER_A", "TOWER_A_1")

    def test_input_validation_invalid_longitude(self, sample_dataframe):
        """Test that invalid longitude raises ValueError."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # Modify data to have invalid longitude
        analyzer.df.loc[0, "LON"] = 200.0  # Invalid longitude > 180
        
        with pytest.raises(ValueError, match="Invalid longitude"):
            analyzer.analyze("TOWER_A", "TOWER_A_1")

    def test_input_validation_invalid_azimuth(self, sample_dataframe):
        """Test that invalid azimuth raises ValueError."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # Modify data to have invalid azimuth
        analyzer.df.loc[0, "Azimuth"] = 400.0  # Invalid azimuth > 360
        
        with pytest.raises(ValueError, match="Invalid azimuth"):
            analyzer.analyze("TOWER_A", "TOWER_A_1")

    def test_analyze_network_returns_all_antennas(self, sample_dataframe):
        """Test analyze_network() returns one entry per unique antenna."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # Run network analysis
        network_results = analyzer.analyze_network()
        
        # Should have one entry per unique antenna (9 total in sample_dataframe)
        assert len(network_results) == 9, "Should have 9 unique antennas"
        
        # Verify all expected antennas are present
        expected_antennas = [
            ("TOWER_A", "TOWER_A_1"), ("TOWER_A", "TOWER_A_2"), ("TOWER_A", "TOWER_A_3"),
            ("TOWER_B", "TOWER_B_1"), ("TOWER_B", "TOWER_B_2"), ("TOWER_B", "TOWER_B_3"),
            ("TOWER_C", "TOWER_C_1"), ("TOWER_C", "TOWER_C_2"), ("TOWER_C", "TOWER_C_3"),
        ]
        for antenna in expected_antennas:
            assert antenna in network_results, f"Missing antenna: {antenna}"

    def test_analyze_network_results_match_individual_analyze(self, sample_dataframe):
        """Test each entry in analyze_network() matches calling analyze() directly."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # Run network analysis
        network_results = analyzer.analyze_network()
        
        # Pick a few antennas and verify their results match direct analyze() calls
        test_antennas = [("TOWER_A", "TOWER_A_1"), ("TOWER_B", "TOWER_B_2")]
        
        for tower, cell in test_antennas:
            # Get result from network analysis
            network_result = network_results[(tower, cell)]
            
            # Run individual analysis
            analyzer.analyze(tower, cell)
            direct_result = analyzer.analysis_results
            
            # Compare the cell names in each category (not the full tuples, since order might vary)
            network_facing = set(entry[1] for entry in network_result["directly_facing"])
            direct_facing = set(entry[1] for entry in direct_result["directly_facing"])
            assert network_facing == direct_facing, \
                f"Directly facing results don't match for {tower}/{cell}"
            
            network_overlap = set(entry[1] for entry in network_result["potential_overlap"])
            direct_overlap = set(entry[1] for entry in direct_result["potential_overlap"])
            assert network_overlap == direct_overlap, \
                f"Potential overlap results don't match for {tower}/{cell}"

    def test_analyze_network_unique_count_matches_dataframe(self, sample_dataframe):
        """Test analyze_network() count equals unique antenna count in DataFrame."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # Count unique antennas in the DataFrame
        unique_count = len(sample_dataframe[["Site_Name", "Cell_name"]].drop_duplicates())
        
        # Run network analysis
        network_results = analyzer.analyze_network()
        
        # Should match
        assert len(network_results) == unique_count, \
            f"Network results count ({len(network_results)}) should equal unique antennas ({unique_count})"

    def test_summarize_network_overlap_correct_counts(self):
        """Test summarize_network_overlap() returns correct counts for hand-built data."""
        # Create hand-built network_results dict with known counts
        network_results = {
            ("TOWER_A", "CELL_1"): {
                "directly_facing": [("T1", "C1", 180, 5.0, "rurale", 180)],
                "potential_overlap": [("T2", "C2", 90, 3.0, "urbaine", 60)],
                "no_overlap": [],
            },
            ("TOWER_B", "CELL_1"): {
                "directly_facing": [],
                "potential_overlap": [("T3", "C3", 45, 2.0, "rurale", 45)],
                "no_overlap": [("T4", "C4", 270, 10.0, "urbaine", 150)],
            },
            ("TOWER_C", "CELL_1"): {
                "directly_facing": [],
                "potential_overlap": [],
                "no_overlap": [("T5", "C5", 0, 15.0, "rurale", 170)],
            },
            ("TOWER_D", "CELL_1"): {
                "directly_facing": [("T6", "C6", 90, 4.0, "urbaine", 180)],
                "potential_overlap": [],
                "no_overlap": [],
            },
        }
        
        # Create minimal analyzer just to call the method
        dummy_df = pd.DataFrame({
            "Site_Name": [], "Cell_name": [], "LAT": [], 
            "LON": [], "Azimuth": [], "type": []
        })
        analyzer = CoverageAnalyzer(dummy_df)
        
        # Get summary
        summary = analyzer.summarize_network_overlap(network_results)
        
        # Verify counts
        assert summary["total_antennas_analyzed"] == 4, "Should have 4 antennas"
        assert summary["antennas_with_directly_facing"] == 2, \
            "Should have 2 antennas with directly_facing (TOWER_A, TOWER_D)"
        assert summary["antennas_with_potential_overlap"] == 2, \
            "Should have 2 antennas with potential_overlap (TOWER_A, TOWER_B)"
        assert summary["antennas_with_no_overlap_only"] == 1, \
            "Should have 1 antenna with no overlap only (TOWER_C)"

    def test_analyze_network_with_existing_fixture(self, sample_dataframe):
        """Test analyze_network() works correctly with existing sample fixture."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # Run network analysis
        network_results = analyzer.analyze_network()
        
        # Sanity checks on the results
        assert len(network_results) > 0, "Should have results"
        
        # Each result should have the expected structure
        for (tower, cell), results in network_results.items():
            assert "directly_facing" in results, "Should have directly_facing key"
            assert "potential_overlap" in results, "Should have potential_overlap key"
            assert "no_overlap" in results, "Should have no_overlap key"
            
            # Each value should be a list
            assert isinstance(results["directly_facing"], list)
            assert isinstance(results["potential_overlap"], list)
            assert isinstance(results["no_overlap"], list)
        
        # Test summarize on these results
        summary = analyzer.summarize_network_overlap(network_results)
        
        # Verify summary structure
        assert "total_antennas_analyzed" in summary
        assert "antennas_with_directly_facing" in summary
        assert "antennas_with_potential_overlap" in summary
        assert "antennas_with_no_overlap_only" in summary
        
        # Total should equal result count
        assert summary["total_antennas_analyzed"] == len(network_results)

    def test_update_azimuth_valid_update(self, sample_dataframe):
        """Test update_azimuth() with valid update changes DataFrame and returns True."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # Get initial azimuth
        initial_azimuth = analyzer.df[analyzer.df["Cell_name"] == "TOWER_A_1"]["Azimuth"].iloc[0]
        assert initial_azimuth == 90
        
        # Update azimuth
        result = analyzer.update_azimuth("TOWER_A", "TOWER_A_1", 135)
        
        # Verify update returned True
        assert result is True, "Should return True on successful update"
        
        # Verify DataFrame was updated
        updated_azimuth = analyzer.df[analyzer.df["Cell_name"] == "TOWER_A_1"]["Azimuth"].iloc[0]
        assert updated_azimuth == 135, "DataFrame should be updated with new azimuth"

    def test_update_azimuth_nonexistent_antenna(self, sample_dataframe):
        """Test update_azimuth() for nonexistent tower/cell returns False and leaves DataFrame unchanged."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # Get initial DataFrame state
        initial_df = analyzer.df.copy()
        
        # Try to update nonexistent antenna
        result = analyzer.update_azimuth("TOWER_Z", "TOWER_Z_99", 180)
        
        # Verify update returned False
        assert result is False, "Should return False when antenna not found"
        
        # Verify DataFrame was not changed
        pd.testing.assert_frame_equal(analyzer.df, initial_df)

    def test_update_azimuth_out_of_range(self, sample_dataframe):
        """Test update_azimuth() with out-of-range azimuth raises ValueError and leaves DataFrame unchanged."""
        analyzer = CoverageAnalyzer(sample_dataframe)
        
        # Get initial DataFrame state
        initial_df = analyzer.df.copy()
        initial_azimuth = analyzer.df[analyzer.df["Cell_name"] == "TOWER_A_1"]["Azimuth"].iloc[0]
        
        # Try to update with invalid azimuth (400° is out of range)
        with pytest.raises(ValueError, match="Invalid azimuth"):
            analyzer.update_azimuth("TOWER_A", "TOWER_A_1", 400)
        
        # Verify DataFrame was not changed
        pd.testing.assert_frame_equal(analyzer.df, initial_df)
        
        # Double-check the specific antenna's azimuth wasn't changed
        current_azimuth = analyzer.df[analyzer.df["Cell_name"] == "TOWER_A_1"]["Azimuth"].iloc[0]
        assert current_azimuth == initial_azimuth, "Azimuth should remain unchanged after failed update"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
