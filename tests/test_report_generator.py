"""
Unit tests for report_generator.py
"""

import pytest
import csv
import os
import pandas as pd
from report_generator import (
    generate_network_summary_report,
    export_flagged_zones_csv,
    print_priority_recommendations,
    run_full_network_analysis
)
from coverage_analyzer import CoverageAnalyzer


class TestGenerateNetworkSummaryReport:
    """Tests for generate_network_summary_report function"""
    
    def test_generates_report_with_correct_sections_and_counts(self):
        """Test that report contains expected section headers and correct counts"""
        flagged_zones = [
            {"tower_name": "T1", "cell_name": "C1", "demand_level": "high", 
             "session_count": 700, "overlap_count": 2, "recommendation": "monitor_high_demand_area"},
            {"tower_name": "T2", "cell_name": "C2", "demand_level": "low", 
             "session_count": 100, "overlap_count": 5, "recommendation": "candidate_for_coverage_reduction"},
            {"tower_name": "T3", "cell_name": "C3", "demand_level": "medium", 
             "session_count": 400, "overlap_count": 1, "recommendation": "no_action_needed"},
            {"tower_name": "T4", "cell_name": "C4", "demand_level": "high", 
             "session_count": 650, "overlap_count": 0, "recommendation": "needs_more_coverage"},
        ]
        
        overlap_summary = {
            "total_antennas_analyzed": 4,
            "antennas_with_directly_facing": 2,
            "antennas_with_potential_overlap": 3,
            "antennas_with_no_overlap_only": 1
        }
        
        report = generate_network_summary_report(flagged_zones, overlap_summary)
        
        # Check for expected section headers
        assert "NETWORK-WIDE COVERAGE AND DEMAND ANALYSIS REPORT" in report
        assert "Overall Network Statistics" in report
        assert "Demand Level Distribution" in report
        assert "Recommendation Breakdown" in report
        
        # Check for correct counts
        assert "Total antennas analyzed: 4" in report
        assert "Antennas with directly facing overlap: 2" in report
        assert "Antennas with potential overlap: 3" in report
        assert "Antennas with no overlap only: 1" in report
        
        assert "Low demand antennas: 1" in report
        assert "Medium demand antennas: 1" in report
        assert "High demand antennas: 2" in report
        
        assert "Needs more coverage: 1" in report
        assert "Monitor high demand area: 1" in report
        assert "Candidate for coverage reduction: 1" in report
        assert "No action needed: 1" in report


class TestExportFlaggedZonesCsv:
    """Tests for export_flagged_zones_csv function"""
    
    def test_writes_csv_with_correct_header_and_rows(self, tmp_path):
        """Test that CSV is written with correct header and row count"""
        flagged_zones = [
            {"tower_name": "T1", "cell_name": "C1", "demand_level": "high", 
             "session_count": 700, "overlap_count": 2, "recommendation": "monitor_high_demand_area"},
            {"tower_name": "T2", "cell_name": "C2", "demand_level": "low", 
             "session_count": 100, "overlap_count": 5, "recommendation": "candidate_for_coverage_reduction"},
        ]
        
        csv_path = tmp_path / "test_export.csv"
        export_flagged_zones_csv(flagged_zones, str(csv_path))
        
        # Verify file exists
        assert csv_path.exists()
        
        # Read back and verify
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            
            # Check row count
            assert len(rows) == 2
            
            # Check header (fieldnames)
            expected_fields = {"tower_name", "cell_name", "demand_level", 
                             "session_count", "overlap_count", "recommendation"}
            assert set(reader.fieldnames) == expected_fields
            
            # Check first row content
            assert rows[0]["tower_name"] == "T1"
            assert rows[0]["cell_name"] == "C1"
            assert rows[0]["demand_level"] == "high"


class TestPrintPriorityRecommendations:
    """Tests for print_priority_recommendations function"""
    
    def test_shows_top_n_sorted_by_session_count(self, capsys):
        """Test that only top_n entries are shown, sorted by session_count descending"""
        flagged_zones = [
            {"tower_name": "T1", "cell_name": "C1", "demand_level": "high", 
             "session_count": 500, "overlap_count": 0, "recommendation": "needs_more_coverage"},
            {"tower_name": "T2", "cell_name": "C2", "demand_level": "high", 
             "session_count": 800, "overlap_count": 0, "recommendation": "needs_more_coverage"},
            {"tower_name": "T3", "cell_name": "C3", "demand_level": "high", 
             "session_count": 650, "overlap_count": 0, "recommendation": "needs_more_coverage"},
            {"tower_name": "T4", "cell_name": "C4", "demand_level": "medium", 
             "session_count": 400, "overlap_count": 2, "recommendation": "no_action_needed"},
        ]
        
        # Call with top_n=2
        print_priority_recommendations(flagged_zones, top_n=2)
        
        captured = capsys.readouterr()
        output = captured.out
        
        # Should show "Showing top 2 of 3"
        assert "Showing top 2 of 3" in output
        
        # Check that T2 (800 sessions) appears before T3 (650 sessions)
        t2_pos = output.find("T2")
        t3_pos = output.find("T3")
        assert t2_pos > 0  # T2 should be in output
        assert t3_pos > 0  # T3 should be in output
        assert t2_pos < t3_pos  # T2 should come before T3
        
        # T1 (500 sessions) should not appear since it's 3rd and we only show top 2
        assert "T1" not in output
    
    def test_prints_friendly_message_when_no_urgent_items(self, capsys):
        """Test that friendly message is printed when no needs_more_coverage items"""
        flagged_zones = [
            {"tower_name": "T1", "cell_name": "C1", "demand_level": "high", 
             "session_count": 700, "overlap_count": 2, "recommendation": "monitor_high_demand_area"},
            {"tower_name": "T2", "cell_name": "C2", "demand_level": "low", 
             "session_count": 100, "overlap_count": 5, "recommendation": "candidate_for_coverage_reduction"},
        ]
        
        print_priority_recommendations(flagged_zones)
        
        captured = capsys.readouterr()
        output = captured.out
        
        # Check for friendly message
        assert "No urgent coverage gaps detected" in output or "no urgent" in output.lower()
        
        # Should not error
        assert "PRIORITY RECOMMENDATIONS" in output


class TestRunFullNetworkAnalysis:
    """Tests for run_full_network_analysis function"""
    
    def test_runs_pipeline_and_returns_correct_structure(self):
        """Test that pipeline runs without error and returns dict with correct keys and types"""
        # Create fixture DataFrame with enough rows for K-Means (at least 3)
        data = {
            "Site_Name": ["Tower_A", "Tower_A", "Tower_B", "Tower_B", "Tower_C", "Tower_C"],
            "Cell_name": ["Cell_A1", "Cell_A2", "Cell_B1", "Cell_B2", "Cell_C1", "Cell_C2"],
            "LAT": [36.8, 36.8, 36.81, 36.81, 36.82, 36.82],
            "LON": [10.18, 10.18, 10.19, 10.19, 10.20, 10.20],
            "Azimuth": [0, 120, 240, 60, 180, 300],
            "type": ["urbaine", "urbaine", "rurale", "urbaine", "rurale", "urbaine"],
            "Site_Code": ["TA001", "TA001", "TB001", "TB001", "TC001", "TC001"]
        }
        df = pd.DataFrame(data)
        analyzer = CoverageAnalyzer(df)
        
        # Run the full pipeline
        result = run_full_network_analysis(analyzer, seed=42)
        
        # Check that result is a dict with expected keys
        assert isinstance(result, dict)
        assert "summary_text" in result
        assert "flagged_zones" in result
        assert "overlap_summary" in result
        
        # Check types
        assert isinstance(result["summary_text"], str)
        assert isinstance(result["flagged_zones"], list)
        assert isinstance(result["overlap_summary"], dict)
        
        # Check that summary_text is not empty
        assert len(result["summary_text"]) > 0
        
        # Check that flagged_zones has entries matching input DataFrame
        assert len(result["flagged_zones"]) == 6
        
        # Check that overlap_summary has expected keys
        assert "total_antennas_analyzed" in result["overlap_summary"]
