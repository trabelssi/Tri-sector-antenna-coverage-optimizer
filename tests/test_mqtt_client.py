"""
Test Suite for MQTT Client

Tests the mqtt_client module including message parsing and client building.
These tests do not require a real MQTT broker connection.
"""

import pytest
from mqtt_client import parse_orientation_message, build_client


class TestMQTTClient:
    """Test cases for mqtt_client module."""

    def test_parse_valid_message(self):
        """Test parse_orientation_message correctly parses a valid topic and payload."""
        topic = "towers/AMIRET_HOJJEJ/antennas/Amiret_Hojjej_1/orientation"
        payload = b'{"azimuth": 95.5}'
        
        result = parse_orientation_message(topic, payload)
        
        assert result["tower_name"] == "AMIRET_HOJJEJ"
        assert result["cell_name"] == "Amiret_Hojjej_1"
        assert result["azimuth"] == 95.5

    def test_parse_malformed_topic_wrong_segments(self):
        """Test parse_orientation_message raises ValueError for wrong number of segments."""
        # Topic with only 3 segments instead of 5
        topic = "towers/TOWER_A/orientation"
        payload = b'{"azimuth": 90}'
        
        with pytest.raises(ValueError, match="Topic must have 5 segments"):
            parse_orientation_message(topic, payload)

    def test_parse_malformed_topic_wrong_keywords(self):
        """Test parse_orientation_message raises ValueError for wrong keywords."""
        # Wrong first segment
        topic = "cells/TOWER_A/antennas/TOWER_A_1/orientation"
        payload = b'{"azimuth": 90}'
        
        with pytest.raises(ValueError, match="Topic must start with 'towers'"):
            parse_orientation_message(topic, payload)
        
        # Wrong middle segment
        topic = "towers/TOWER_A/cells/TOWER_A_1/orientation"
        payload = b'{"azimuth": 90}'
        
        with pytest.raises(ValueError, match="must be 'antennas'"):
            parse_orientation_message(topic, payload)
        
        # Wrong last segment
        topic = "towers/TOWER_A/antennas/TOWER_A_1/azimuth"
        payload = b'{"azimuth": 90}'
        
        with pytest.raises(ValueError, match="must end with 'orientation'"):
            parse_orientation_message(topic, payload)

    def test_parse_invalid_json_payload(self):
        """Test parse_orientation_message raises ValueError for invalid JSON."""
        topic = "towers/TOWER_A/antennas/TOWER_A_1/orientation"
        
        # Not valid JSON
        payload = b'not json at all'
        
        with pytest.raises(ValueError, match="Invalid JSON payload"):
            parse_orientation_message(topic, payload)
        
        # Malformed JSON
        payload = b'{"azimuth": }'
        
        with pytest.raises(ValueError, match="Invalid JSON payload"):
            parse_orientation_message(topic, payload)

    def test_parse_missing_azimuth_field(self):
        """Test parse_orientation_message raises ValueError for missing azimuth field."""
        topic = "towers/TOWER_A/antennas/TOWER_A_1/orientation"
        
        # Missing azimuth field
        payload = b'{"power": 100, "frequency": 2400}'
        
        with pytest.raises(ValueError, match="Missing required field 'azimuth'"):
            parse_orientation_message(topic, payload)

    def test_parse_out_of_range_azimuth(self):
        """Test parse_orientation_message raises ValueError for out-of-range azimuth."""
        topic = "towers/TOWER_A/antennas/TOWER_A_1/orientation"
        
        # Azimuth too high
        payload = b'{"azimuth": 400}'
        
        with pytest.raises(ValueError, match="Invalid azimuth: 400"):
            parse_orientation_message(topic, payload)
        
        # Azimuth negative
        payload = b'{"azimuth": -10}'
        
        with pytest.raises(ValueError, match="Invalid azimuth: -10"):
            parse_orientation_message(topic, payload)
        
        # Azimuth way out of range
        payload = b'{"azimuth": 500}'
        
        with pytest.raises(ValueError, match="Azimuth must be between 0 and 360"):
            parse_orientation_message(topic, payload)

    def test_parse_non_numeric_azimuth(self):
        """Test parse_orientation_message raises ValueError for non-numeric azimuth."""
        topic = "towers/TOWER_A/antennas/TOWER_A_1/orientation"
        
        # String azimuth
        payload = b'{"azimuth": "ninety"}'
        
        with pytest.raises(ValueError, match="Azimuth must be numeric"):
            parse_orientation_message(topic, payload)

    def test_build_client_returns_instance(self):
        """Test build_client returns an mqtt.Client instance with callbacks attached."""
        # Build client without connecting
        client = build_client()
        
        # Verify it's an mqtt.Client instance
        assert client is not None
        
        # Verify callbacks are attached
        assert client.on_connect is not None, "on_connect callback should be attached"
        assert client.on_message is not None, "on_message callback should be attached"
        assert client.on_disconnect is not None, "on_disconnect callback should be attached"

    def test_build_client_with_custom_settings(self):
        """Test build_client accepts custom broker host and port."""
        # Build client with custom settings
        client = build_client(broker_host="test.example.com", broker_port=8883)
        
        # Verify custom settings are stored
        assert client._broker_host == "test.example.com"
        assert client._broker_port == 8883

    def test_build_client_with_callback(self):
        """Test build_client accepts and stores custom callback."""
        # Define a simple callback
        callback_called = []
        
        def custom_callback(tower_name, cell_name, azimuth):
            callback_called.append((tower_name, cell_name, azimuth))
        
        # Build client with callback
        client = build_client(on_message_callback=custom_callback)
        
        # Verify callback is stored
        assert client._custom_callback is not None
        assert client._custom_callback == custom_callback


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
