"""
Haversine Distance Calculator Module

This module provides a function to calculate the great-circle distance between
two points on Earth, specified by their latitude and longitude coordinates.
"""

import numpy as np


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great-circle distance between two points on Earth using
    the Haversine formula.

    The Haversine formula is used to calculate the shortest distance between
    two points on a sphere given their latitudes and longitudes.

    Parameters
    ----------
    lat1 : float
        Latitude of the first point in decimal degrees (-90 to 90)
    lon1 : float
        Longitude of the first point in decimal degrees (-180 to 180)
    lat2 : float
        Latitude of the second point in decimal degrees (-90 to 90)
    lon2 : float
        Longitude of the second point in decimal degrees (-180 to 180)

    Returns
    -------
    float
        The great-circle distance between the two points in kilometers

    Examples
    --------
    >>> distance = haversine(35.5030, 10.8145, 36.1234, 9.5678)
    >>> print(f"Distance: {distance:.2f} km")
    """
    # Earth's radius in kilometers
    R = 6371.0

    # Convert latitude and longitude from degrees to radians
    lat1_rad, lon1_rad, lat2_rad, lon2_rad = map(np.radians, [lat1, lon1, lat2, lon2])

    # Differences
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    # Haversine formula
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon / 2) ** 2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))

    # Calculate distance
    distance = R * c

    return distance


if __name__ == "__main__":
    # Self-test: Calculate distance between Tunis and Sfax, Tunisia
    # Tunis: 36.8065°N, 10.1815°E
    # Sfax: 34.7398°N, 10.7600°E
    # Expected distance: approximately 270 km
    
    tunis_lat, tunis_lon = 36.8065, 10.1815
    sfax_lat, sfax_lon = 34.7398, 10.7600
    
    distance_km = haversine(tunis_lat, tunis_lon, sfax_lat, sfax_lon)
    
    print("=" * 60)
    print("HAVERSINE FORMULA SELF-TEST")
    print("=" * 60)
    print(f"\nLocation 1 (Tunis): {tunis_lat}°N, {tunis_lon}°E")
    print(f"Location 2 (Sfax): {sfax_lat}°N, {sfax_lon}°E")
    print(f"\nCalculated Distance: {distance_km:.2f} km")
    print(f"Expected Distance: ~270 km")
    print(f"Status: {'✓ PASS' if 260 < distance_km < 280 else '✗ FAIL'}")
    print("=" * 60)
