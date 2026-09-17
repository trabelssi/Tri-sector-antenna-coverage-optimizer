"""
Integration Test Suite for Data Loader and Coverage Analyzer

Tests that data loaded through data_loader.load_data() (Excel, CSV, JSON)
integrates correctly with CoverageAnalyzer and produces consistent analysis results.
"""

import pytest
import pandas as pd
from pathlib import Path
from data_loader import load_data
from coverage_analyzer import CoverageAnalyzer


class TestLoaderAnalyzerIntegration:
    """Integration tests for data_loader + coverage_analyzer."""

    @pytest.fixture
    def sample_data_dict(self):
        """
        Create sample tower data with known interference relationships.
        
        Setup:
        - TOWER_A_1 at (35.5030, 10.8145), azimuth=90 (East), rurale
        - TOWER_A_2 at same location, azimuth=210, rurale
        - TOWER_B_1 at (35.5100, 10.8200), azimuth=270 (West), urbaine
          -> 270° - 90° = 180° difference = DIRECTLY_FACING with TOWER_A_1
        - TOWER_B_2 at same location, azimuth=150, urbaine
          -> 150° - 90° = 60° difference = POTENTIAL_OVERLAP with TOWER_A_1
        - TOWER_C_1 at (35.5200, 10.8300), azimuth=45, rurale
          -> 90° - 45° = 45° difference = POTENTIAL_OVERLAP with TOWER_A_1
        """
        return {
            "Site_Name": ["TOWER_A", "TOWER_A", "TOWER_B", "TOWER_B", "TOWER_C"],
            "Site_Code": ["MON001", "MON001", "MON002", "MON002", "MON003"],
            "Cell_name": ["TOWER_A_1", "TOWER_A_2", "TOWER_B_1", "TOWER_B_2", "TOWER_C_1"],
            "LAT": [35.5030, 35.5030, 35.5100, 35.5100, 35.5200],
            "LON": [10.8145, 10.8145, 10.8200, 10.8200, 10.8300],
            "Azimuth": [90, 210, 270, 150, 45],
            "type": ["rurale", "rurale", "urbaine", "urbaine", "rurale"],
        }

    def test_excel_loader_feeds_analyzer_correctly(self, tmp_path, sample_data_dict):
        """
        Test that Excel data loaded via data_loader produces correct analysis results.
        
        This establishes the baseline: data_loader.load_data() for Excel should
        produce the same analysis results as the original pd.read_excel() approach.
        """
        # Create Excel file
        excel_file = tmp_path / "towers.xlsx"
        df = pd.DataFrame(sample_data_dict)
        df.to_excel(excel_file, index=False)
        
        # Load via data_loader (includes validation/cleaning)
        loaded_df = load_data(str(excel_file))
        
        # Create analyzer and analyze TOWER_A_1
        analyzer = CoverageAnalyzer(loaded_df)
        results = analyzer.analyze("TOWER_A", "TOWER_A_1")
        
        # Verify expected interference classifications
        # TOWER_B_1 should be directly facing (180° difference)
        directly_facing_names = [entry[1] for entry in results["directly_facing"]]
        assert "TOWER_B_1" in directly_facing_names, "TOWER_B_1 should be directly facing TOWER_A_1"
        
        # TOWER_B_2 and TOWER_C_1 should have potential overlap
        overlap_names = [entry[1] for entry in results["potential_overlap"]]
        assert "TOWER_B_2" in overlap_names, "TOWER_B_2 should have potential overlap with TOWER_A_1"
        assert "TOWER_C_1" in overlap_names, "TOWER_C_1 should have potential overlap with TOWER_A_1"
        
        # Verify we got some results
        assert len(results["directly_facing"]) >= 1
        assert len(results["potential_overlap"]) >= 2

    def test_csv_json_produce_identical_results_to_excel(self, tmp_path, sample_data_dict):
        """
        Test that CSV and JSON formats produce identical analysis results to Excel.
        
        All three formats loading the same underlying data should produce the
        same analyze() results for the same antenna (after validate_and_clean).
        """
        # Create all three file formats with identical data
        excel_file = tmp_path / "towers.xlsx"
        csv_file = tmp_path / "towers.csv"
        json_file = tmp_path / "towers.json"
        
        df = pd.DataFrame(sample_data_dict)
        df.to_excel(excel_file, index=False)
        df.to_csv(csv_file, index=False)
        df.to_json(json_file, orient="records", indent=2)
        
        # Load all three formats
        excel_df = load_data(str(excel_file))
        csv_df = load_data(str(csv_file))
        json_df = load_data(str(json_file))
        
        # Analyze TOWER_A_1 with each
        excel_analyzer = CoverageAnalyzer(excel_df)
        csv_analyzer = CoverageAnalyzer(csv_df)
        json_analyzer = CoverageAnalyzer(json_df)
        
        excel_results = excel_analyzer.analyze("TOWER_A", "TOWER_A_1")
        csv_results = csv_analyzer.analyze("TOWER_A", "TOWER_A_1")
        json_results = json_analyzer.analyze("TOWER_A", "TOWER_A_1")
        
        # Extract cell names from each category for comparison
        excel_facing = set(entry[1] for entry in excel_results["directly_facing"])
        csv_facing = set(entry[1] for entry in csv_results["directly_facing"])
        json_facing = set(entry[1] for entry in json_results["directly_facing"])
        
        excel_overlap = set(entry[1] for entry in excel_results["potential_overlap"])
        csv_overlap = set(entry[1] for entry in csv_results["potential_overlap"])
        json_overlap = set(entry[1] for entry in json_results["potential_overlap"])
        
        # All three formats should produce identical classifications
        assert excel_facing == csv_facing == json_facing, \
            "Directly facing antennas should be identical across all formats"
        assert excel_overlap == csv_overlap == json_overlap, \
            "Potential overlap antennas should be identical across all formats"
        
        # Verify the specific expected results
        assert "TOWER_B_1" in excel_facing
        assert "TOWER_B_2" in excel_overlap
        assert "TOWER_C_1" in excel_overlap

    def test_dropped_rows_excluded_from_analysis(self, tmp_path):
        """
        Test that rows dropped by validate_and_clean are truly excluded from analysis.
        
        If a row has null Azimuth and is dropped during validation, it should not
        appear in any analyze() results for other antennas.
        """
        # Create data with one row that will be dropped (null Azimuth)
        data_with_invalid = {
            "Site_Name": ["TOWER_A", "TOWER_B", "TOWER_C"],
            "Site_Code": ["MON001", "MON002", "MON003"],
            "Cell_name": ["TOWER_A_1", "TOWER_B_1", "TOWER_C_INVALID"],
            "LAT": [35.5030, 35.5100, 35.5200],
            "LON": [10.8145, 10.8200, 10.8300],
            "Azimuth": [90, 270, None],  # TOWER_C_INVALID has null Azimuth
            "type": ["rurale", "urbaine", "rurale"],
        }
        
        # Create CSV file (easier to handle None values)
        csv_file = tmp_path / "towers_with_invalid.csv"
        df = pd.DataFrame(data_with_invalid)
        df.to_csv(csv_file, index=False)
        
        # Load via data_loader (should drop TOWER_C_INVALID)
        loaded_df = load_data(str(csv_file))
        
        # Verify TOWER_C_INVALID was dropped
        assert "TOWER_C_INVALID" not in loaded_df["Cell_name"].values, \
            "TOWER_C_INVALID should have been dropped during validation"
        
        # Analyze TOWER_A_1
        analyzer = CoverageAnalyzer(loaded_df)
        results = analyzer.analyze("TOWER_A", "TOWER_A_1")
        
        # Get all cell names from all result categories
        all_result_cells = []
        all_result_cells.extend([entry[1] for entry in results["directly_facing"]])
        all_result_cells.extend([entry[1] for entry in results["potential_overlap"]])
        all_result_cells.extend([entry[1] for entry in results["no_overlap"]])
        
        # TOWER_C_INVALID should not appear anywhere in the results
        assert "TOWER_C_INVALID" not in all_result_cells, \
            "Dropped antenna should not appear in any analysis results"
        
        # TOWER_B_1 should still be present (not dropped)
        assert "TOWER_B_1" in all_result_cells, \
            "Valid antenna should still appear in analysis results"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
