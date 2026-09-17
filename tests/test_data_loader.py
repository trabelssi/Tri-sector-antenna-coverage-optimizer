"""
Test Suite for Data Loader

Tests the data_loader module including Excel, CSV, and JSON loading,
as well as validation and cleaning functionality.
"""

import pytest
import pandas as pd
from pathlib import Path
from data_loader import load_data, validate_and_clean, REQUIRED_COLUMNS


class TestDataLoader:
    """Test cases for data_loader module."""

    @pytest.fixture
    def sample_data_dict(self):
        """Create sample data dictionary for testing."""
        return {
            "Site_Name": ["TOWER_A", "TOWER_A", "TOWER_B"],
            "Site_Code": ["MON001", "MON001", "MON002"],
            "Cell_name": ["TOWER_A_1", "TOWER_A_2", "TOWER_B_1"],
            "LAT": [35.5030, 35.5030, 35.5100],
            "LON": [10.8145, 10.8145, 10.8200],
            "Azimuth": [90, 210, 270],
            "type": ["rurale", "rurale", "urbaine"],
        }

    @pytest.fixture
    def sample_dataframe(self, sample_data_dict):
        """Create a sample DataFrame for testing."""
        return pd.DataFrame(sample_data_dict)

    def test_load_excel_file(self, tmp_path, sample_dataframe):
        """Test loading a valid Excel file returns DataFrame with required columns."""
        # Create a temporary Excel file
        excel_file = tmp_path / "test_data.xlsx"
        sample_dataframe.to_excel(excel_file, index=False)
        
        # Load the file
        df = load_data(str(excel_file))
        
        # Verify all required columns are present
        for col in REQUIRED_COLUMNS:
            assert col in df.columns, f"Missing required column: {col}"
        
        # Verify data integrity
        assert len(df) == 3
        assert df["Site_Name"].tolist() == ["TOWER_A", "TOWER_A", "TOWER_B"]

    def test_load_csv_file(self, tmp_path, sample_dataframe):
        """Test loading a valid CSV file returns equivalent DataFrame."""
        # Create a temporary CSV file
        csv_file = tmp_path / "test_data.csv"
        sample_dataframe.to_csv(csv_file, index=False)
        
        # Load the file
        df = load_data(str(csv_file))
        
        # Verify all required columns are present
        for col in REQUIRED_COLUMNS:
            assert col in df.columns, f"Missing required column: {col}"
        
        # Verify data integrity
        assert len(df) == 3
        assert df["Site_Name"].tolist() == ["TOWER_A", "TOWER_A", "TOWER_B"]

    def test_load_json_file(self, tmp_path, sample_data_dict):
        """Test loading a valid JSON file (list-of-records) returns equivalent DataFrame."""
        # Create a temporary JSON file
        json_file = tmp_path / "test_data.json"
        df_temp = pd.DataFrame(sample_data_dict)
        df_temp.to_json(json_file, orient="records", indent=2)
        
        # Load the file
        df = load_data(str(json_file))
        
        # Verify all required columns are present
        for col in REQUIRED_COLUMNS:
            assert col in df.columns, f"Missing required column: {col}"
        
        # Verify data integrity
        assert len(df) == 3
        assert set(df["Site_Name"].tolist()) == {"TOWER_A", "TOWER_B"}

    def test_unsupported_file_extension(self, tmp_path):
        """Test loading a file with unsupported extension raises ValueError."""
        # Create a text file
        txt_file = tmp_path / "test_data.txt"
        txt_file.write_text("some text content")
        
        # Attempt to load should raise ValueError
        with pytest.raises(ValueError, match="Unsupported file type: .txt"):
            load_data(str(txt_file))

    def test_nonexistent_file_path(self):
        """Test loading a nonexistent file path raises FileNotFoundError."""
        nonexistent_path = "path/to/nonexistent/file.xlsx"
        
        with pytest.raises(FileNotFoundError, match="Data file not found"):
            load_data(nonexistent_path)

    def test_validate_missing_column(self, sample_dataframe):
        """Test validate_and_clean raises ValueError when required column is missing."""
        # Remove a required column
        df_missing = sample_dataframe.drop(columns=["Azimuth"])
        
        with pytest.raises(ValueError, match="Missing required columns: Azimuth"):
            validate_and_clean(df_missing)

    def test_validate_drops_null_rows(self, sample_data_dict):
        """Test validate_and_clean drops rows with null values in required columns."""
        # Create DataFrame with null values
        df_with_nulls = pd.DataFrame(sample_data_dict)
        df_with_nulls.loc[1, "LAT"] = None
        df_with_nulls.loc[2, "Cell_name"] = None
        
        initial_count = len(df_with_nulls)
        df_cleaned = validate_and_clean(df_with_nulls)
        
        # Should drop 2 rows with null values
        assert len(df_cleaned) == initial_count - 2
        assert len(df_cleaned) == 1

    def test_validate_drops_non_numeric_values(self):
        """Test validate_and_clean drops rows where LAT/LON/Azimuth are non-numeric."""
        # Create DataFrame with non-numeric values directly
        data = {
            "Site_Name": ["TOWER_A", "TOWER_B", "TOWER_C"],
            "Site_Code": ["MON001", "MON002", "MON003"],
            "Cell_name": ["TOWER_A_1", "TOWER_B_1", "TOWER_C_1"],
            "LAT": ["invalid", 35.5100, 35.5200],
            "LON": [10.8145, "not_a_number", 10.8300],
            "Azimuth": [90, 210, "bad_value"],
            "type": ["rurale", "urbaine", "rurale"],
        }
        df_invalid = pd.DataFrame(data)
        
        df_cleaned = validate_and_clean(df_invalid)
        
        # All rows should be dropped due to non-numeric values
        assert len(df_cleaned) == 0

    def test_validate_normalizes_type_column(self):
        """Test validate_and_clean lowercases and strips whitespace from type column."""
        # Create DataFrame with various type formats
        data = {
            "Site_Name": ["TOWER_A", "TOWER_B", "TOWER_C", "TOWER_D"],
            "Site_Code": ["MON001", "MON002", "MON003", "MON004"],
            "Cell_name": ["TOWER_A_1", "TOWER_B_1", "TOWER_C_1", "TOWER_D_1"],
            "LAT": [35.5030, 35.5100, 35.5200, 35.5300],
            "LON": [10.8145, 10.8200, 10.8300, 10.8400],
            "Azimuth": [90, 180, 270, 0],
            "type": ["  Rurale  ", "URBAINE", "  RURALE", "Urbaine  "],
        }
        df_unnormalized = pd.DataFrame(data)
        
        df_cleaned = validate_and_clean(df_unnormalized)
        
        # All type values should be lowercase and stripped
        assert df_cleaned["type"].tolist() == ["rurale", "urbaine", "rurale", "urbaine"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
