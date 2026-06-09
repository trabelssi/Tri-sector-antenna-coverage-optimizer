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


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
