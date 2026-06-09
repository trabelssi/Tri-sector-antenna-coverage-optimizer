"""
Test Suite for Haversine Distance Calculation

Tests the haversine function with known real-world distances.
"""

import pytest
from haversine import haversine


class TestHaversineDistance:
    """Test cases for haversine distance calculation."""

    def test_distance_tunis_to_sfax(self):
        """Test distance between Tunis and Sfax, Tunisia (~270 km)."""
        # Tunis: 36.8065°N, 10.1815°E
        # Sfax: 34.7398°N, 10.7600°E
        tunis_lat, tunis_lon = 36.8065, 10.1815
        sfax_lat, sfax_lon = 34.7398, 10.7600
        
        distance = haversine(tunis_lat, tunis_lon, sfax_lat, sfax_lon)
        
        # Expected distance is approximately 270 km (±5% tolerance)
        assert 260 < distance < 280, f"Expected ~270 km, got {distance:.2f} km"

    def test_distance_zero(self):
        """Test distance between same coordinates is zero."""
        distance = haversine(35.5, 10.8, 35.5, 10.8)
        assert distance < 0.001, "Distance between same points should be ~0"

    def test_distance_equator_to_north_pole(self):
        """Test distance from equator to north pole (10,007 km)."""
        distance = haversine(0, 0, 90, 0)
        # Expected: ~10,007 km (quarter of Earth's circumference)
        assert 9900 < distance < 10100, f"Expected ~10,007 km, got {distance:.2f} km"

    def test_distance_symmetry(self):
        """Test that distance is same in both directions."""
        lat1, lon1 = 35.5, 10.8
        lat2, lon2 = 36.0, 11.0
        
        distance1 = haversine(lat1, lon1, lat2, lon2)
        distance2 = haversine(lat2, lon2, lat1, lon1)
        
        assert abs(distance1 - distance2) < 0.0001, "Distance should be symmetric"

    def test_distance_antipodal_points(self):
        """Test distance between antipodal points (opposite sides of Earth)."""
        # Approximately half Earth's circumference: ~20,036 km
        distance = haversine(0, 0, 0, 180)
        
        assert 19900 < distance < 20200, f"Expected ~20,036 km, got {distance:.2f} km"

    def test_distance_small_difference(self):
        """Test distance with small coordinate differences (few km)."""
        # Approximately 1 degree latitude ≈ 111 km
        distance = haversine(35.0, 10.0, 36.0, 10.0)
        
        assert 100 < distance < 120, f"Expected ~111 km, got {distance:.2f} km"

    def test_positive_distance(self):
        """Test that distance is always positive."""
        distance = haversine(10.5, 20.3, 15.7, 30.2)
        assert distance > 0, "Distance should always be positive"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
