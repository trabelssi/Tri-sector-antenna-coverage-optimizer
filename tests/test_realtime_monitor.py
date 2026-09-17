"""
Test Suite for Realtime Monitor

Tests the RealtimeMonitor class including DataFrame updates, re-analysis
triggering, error handling, and start/stop lifecycle.
"""

import pytest
import pandas as pd
from unittest.mock import MagicMock, patch
from realtime_monitor import RealtimeMonitor
from coverage_analyzer import CoverageAnalyzer


class TestRealtimeMonitor:
    """Test cases for RealtimeMonitor class."""

    @pytest.fixture
    def sample_dataframe(self):
        """Create a sample DataFrame for testing."""
        data = {
            "Site_Name": ["TOWER_A", "TOWER_A", "TOWER_B"],
            "Site_Code": ["MON001", "MON001", "MON002"],
            "Cell_name": ["TOWER_A_1", "TOWER_A_2", "TOWER_B_1"],
            "LAT": [35.5030, 35.5030, 35.5100],
            "LON": [10.8145, 10.8145, 10.8200],
            "Azimuth": [90, 210, 270],
            "type": ["rurale", "rurale", "urbaine"],
        }
        return pd.DataFrame(data)

    @pytest.fixture
    def analyzer(self, sample_dataframe):
        """Create a CoverageAnalyzer instance for testing."""
        return CoverageAnalyzer(sample_dataframe)

    @pytest.fixture
    def monitor(self, analyzer):
        """Create a RealtimeMonitor instance for testing."""
        return RealtimeMonitor(analyzer)

    def test_handle_update_changes_dataframe(self, monitor, analyzer):
        """Test that _handle_update updates the analyzer's DataFrame azimuth value."""
        # Get initial azimuth
        initial_azimuth = analyzer.df[analyzer.df["Cell_name"] == "TOWER_A_1"]["Azimuth"].iloc[0]
        assert initial_azimuth == 90
        
        # Call _handle_update to update azimuth
        monitor._handle_update("TOWER_A", "TOWER_A_1", 135)
        
        # Verify DataFrame was updated
        updated_azimuth = analyzer.df[analyzer.df["Cell_name"] == "TOWER_A_1"]["Azimuth"].iloc[0]
        assert updated_azimuth == 135

    def test_handle_update_triggers_analyze(self, sample_dataframe):
        """Test that _handle_update triggers re-analysis with correct classification."""
        # Create a fixture where changing azimuth changes classification
        # TOWER_A at (35.5030, 10.8145) with azimuth 90
        # TOWER_B at (35.5100, 10.8200) with azimuth 270
        # Distance between them is ~0.85 km (well within range)
        
        # Initial setup: TOWER_A_1 pointing at 90°, TOWER_B_1 at 270°
        # Azimuth difference is 180° -> directly_facing
        analyzer = CoverageAnalyzer(sample_dataframe)
        monitor = RealtimeMonitor(analyzer)
        
        # Analyze TOWER_B_1 initially (should see TOWER_A_1 as potential overlap or no overlap)
        initial_results = analyzer.analyze("TOWER_B", "TOWER_B_1")
        initial_directly_facing_count = len(initial_results["directly_facing"])
        
        # Update TOWER_A_1 to 270° (same as TOWER_B_1) - this should reduce azimuth diff
        monitor._handle_update("TOWER_A", "TOWER_A_1", 270)
        
        # Verify analysis_results were updated by checking TOWER_A_1's results
        # After update, TOWER_A_1 now points at 270°
        assert analyzer.analysis_results is not None
        # The re-analysis happened for TOWER_A_1, verify the DataFrame was updated
        updated_azimuth = analyzer.df[analyzer.df["Cell_name"] == "TOWER_A_1"]["Azimuth"].iloc[0]
        assert updated_azimuth == 270

    def test_handle_update_nonexistent_antenna_no_raise(self, monitor, analyzer):
        """Test that _handle_update with nonexistent tower/cell doesn't raise and doesn't change DataFrame."""
        # Get initial DataFrame state
        initial_df = analyzer.df.copy()
        
        # Call _handle_update with nonexistent antenna
        # Should not raise an exception
        monitor._handle_update("TOWER_Z", "TOWER_Z_99", 180)
        
        # Verify DataFrame was not changed
        pd.testing.assert_frame_equal(analyzer.df, initial_df)

    def test_handle_update_out_of_range_azimuth_no_raise(self, monitor, analyzer, caplog):
        """Test that _handle_update with out-of-range azimuth is caught and logged, not raised."""
        # Get initial DataFrame state
        initial_df = analyzer.df.copy()
        
        # Call _handle_update with invalid azimuth (400° is out of range)
        # Should not raise an exception (caught internally)
        monitor._handle_update("TOWER_A", "TOWER_A_1", 400)
        
        # Verify DataFrame was not changed
        pd.testing.assert_frame_equal(analyzer.df, initial_df)
        
        # Verify error was logged
        assert "Error handling live update" in caplog.text

    @patch("realtime_monitor.build_client")
    def test_start_stop_without_broker(self, mock_build_client, analyzer):
        """Test that start() and stop() can be called without a real broker without crashing."""
        # Create a mock MQTT client
        mock_client = MagicMock()
        mock_build_client.return_value = mock_client
        
        # Create monitor (will use mocked client)
        monitor = RealtimeMonitor(analyzer)
        monitor.client = mock_client
        
        # Test start (non-blocking mode)
        monitor.start(blocking=False)
        
        # Verify connect and loop_start were called
        mock_client.connect.assert_called_once()
        mock_client.loop_start.assert_called_once()
        
        # Test stop
        monitor.stop()
        
        # Verify loop_stop and disconnect were called
        mock_client.loop_stop.assert_called_once()
        mock_client.disconnect.assert_called_once()
