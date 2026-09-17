# Data Format Specification

## Overview

This directory should contain the data file with tower and antenna information used by the Tri-Sector Antenna Coverage Optimizer. The tool supports multiple file formats (Excel, CSV, JSON) and expects a specific data structure to properly analyze antenna coverage and interference patterns.

## Supported File Formats

The tool accepts data in three formats:
- **Excel**: `.xlsx` or `.xls` files
- **CSV**: `.csv` files (comma-separated values)
- **JSON**: `.json` files (list of records)

All formats must contain the same required columns/fields.

## Excel File Format

### File Name
Suggested: `basesites.xlsx` or similar

### Required Sheet Name
- Sheet name should be the default first sheet in workbook

## CSV File Format

### File Name
Suggested: `basesites.csv` or similar

### Format
Standard comma-separated values with header row containing column names.

## JSON File Format

### File Name
Suggested: `basesites.json` or similar

### Format
JSON array of objects, where each object represents one antenna/cell:

```json
[
  {
    "Site_Name": "AMIRET_HOJJEJ",
    "Site_Code": "MON1321",
    "Cell_name": "Amiret_Hojjej_1",
    "LAT": 35.50301,
    "LON": 10.814571,
    "Azimuth": 90,
    "type": "rurale"
  },
  {
    "Site_Name": "AMIRET_HOJJEJ",
    "Site_Code": "MON1321",
    "Cell_name": "Amiret_Hojjej_2",
    "LAT": 35.50301,
    "LON": 10.814571,
    "Azimuth": 210,
    "type": "rurale"
  }
]
```

## Column Specifications (All Formats)

| Column Name | Data Type | Required | Description | Example |
|------------|-----------|----------|-------------|---------|
| `Site_Name` | String | ✓ | Unique identifier for the tower | `AMIRET_HOJJEJ` |
| `Site_Code` | String | ✓ | Facility/location code | `MON1321` |
| `Cell_name` | String | ✓ | Unique identifier for the antenna/cell | `Amiret_Hojjej_1` |
| `LAT` | Float | ✓ | Latitude in decimal degrees (-90 to 90) | `35.50301` |
| `LON` | Float | ✓ | Longitude in decimal degrees (-180 to 180) | `10.814571` |
| `Azimuth` | Integer/Float | ✓ | Antenna orientation (0-360°, where 0°=North) | `90` (East), `180` (South), `270` (West) |
| `type` | String | ✓ | Tower classification: `urbaine` or `rurale` | `rurale` |

### Additional Columns (Optional)

You may include additional columns for reference without affecting analysis:
- `Power` - Transmitted power (watts)
- `Frequency` - Operating frequency (MHz)
- `Tilt` - Physical tilt angle
- `Height` - Tower height (meters)
- `Installation_Date` - Date installed
- `Status` - Active/Inactive status

## Data Validation Rules

### Latitude/Longitude
- **Range**: LAT (-90 to 90), LON (-180 to 180)
- **Precision**: Minimum 4 decimal places recommended (±11m accuracy)
- **Format**: Decimal degrees (not degrees/minutes/seconds)
- **Projection**: WGS84 (EPSG:4326)

### Azimuth
- **Range**: 0° to 360°
- **Convention**: 
  - 0° or 360° = North (↑)
  - 90° = East (→)
  - 180° = South (↓)
  - 270° = West (←)
- **Type**: Can be integer or float

### Tower Type
- **Valid Values**: 
  - `urbaine` (urban) → 15 km analysis range
  - `rurale` (rural) → 30 km analysis range
- **Case-Insensitive**: `URBAINE`, `Urbaine`, `urbaine` all accepted
- **Default Range**: 30 km if unrecognized

### Tower & Cell Names
- **Format**: alphanumeric, underscores, hyphens allowed
- **Uniqueness**: Each `Cell_name` must be unique across entire dataset
- **Length**: Recommended max 50 characters

## Sample Data

```
Site_Name,Site_Code,Cell_name,LAT,LON,Azimuth,type
AMIRET_HOJJEJ,MON1321,Amiret_Hojjej_1,35.50301,10.814571,90,rurale
AMIRET_HOJJEJ,MON1321,Amiret_Hojjej_2,35.50301,10.814571,210,rurale
AMIRET_HOJJEJ,MON1321,Amiret_Hojjej_3,35.50301,10.814571,330,rurale
TOUAZRA_GSM,ALP0456,Touazra_1,35.45234,10.92341,30,rurale
TOUAZRA_GSM,ALP0456,Touazra_2,35.45234,10.92341,150,rurale
TOUAZRA_GSM,ALP0456,Touazra_3,35.45234,10.92341,270,rurale
SHRAHIL_GSM,UBS0789,Shrahil_1,35.58901,10.77234,10,urbaine
SHRAHIL_GSM,UBS0789,Shrahil_2,35.58901,10.77234,130,urbaine
SHRAHIL_GSM,UBS0789,Shrahil_3,35.58901,10.77234,250,urbaine
```

## Excel File Example

### Visual Layout

| Site_Name | Site_Code | Cell_name | LAT | LON | Azimuth | type |
|---|---|---|---|---|---|---|
| AMIRET_HOJJEJ | MON1321 | Amiret_Hojjej_1 | 35.50301 | 10.814571 | 90 | rurale |
| AMIRET_HOJJEJ | MON1321 | Amiret_Hojjej_2 | 35.50301 | 10.814571 | 210 | rurale |
| AMIRET_HOJJEJ | MON1321 | Amiret_Hojjej_3 | 35.50301 | 10.814571 | 330 | rurale |
| TOUAZRA_GSM | ALP0456 | Touazra_1 | 35.45234 | 10.92341 | 30 | rurale |

## Data Quality Checklist

Before running analysis, ensure:

- [ ] All required columns are present (6 columns minimum)
- [ ] No empty cells in required columns
- [ ] Latitude values between -90 and 90
- [ ] Longitude values between -180 and 180
- [ ] Azimuth values between 0 and 360
- [ ] Tower type is either `urbaine` or `rurale`
- [ ] All `Cell_name` values are unique
- [ ] All rows have consistent number of columns
- [ ] File encoding is UTF-8 or ASCII
- [ ] File is not password-protected or read-only

## Data Import Tips

### From Network Management System

If exporting from your existing network management system:

1. Export as CSV or Excel format
2. Ensure columns are properly labeled
3. Remove any header rows or comments
4. Verify all values are in correct format
5. Check for special characters in names

### From GPS/Survey Data

When converting from field survey data:

1. Convert coordinates to decimal degrees (not DMS)
2. Ensure WGS84 datum is used
3. Validate azimuth measurements
4. Cross-reference with tower classifications
5. Fill in any missing Site_Code values

### Data Cleaning Script (Python)

```python
import pandas as pd

# Load and validate data
df = pd.read_excel('basesites.xlsx')

# Check required columns
required_cols = ['Site_Name', 'Site_Code', 'Cell_name', 'LAT', 'LON', 'Azimuth', 'type']
missing = [col for col in required_cols if col not in df.columns]
if missing:
    print(f"Missing columns: {missing}")

# Validate data types
df['LAT'] = pd.to_numeric(df['LAT'], errors='coerce')
df['LON'] = pd.to_numeric(df['LON'], errors='coerce')
df['Azimuth'] = pd.to_numeric(df['Azimuth'], errors='coerce')

# Check for null values
print("Null values:\n", df.isnull().sum())

# Validate ranges
print("LAT range:", df['LAT'].min(), "to", df['LAT'].max())
print("LON range:", df['LON'].min(), "to", df['LON'].max())
print("Azimuth range:", df['Azimuth'].min(), "to", df['Azimuth'].max())

# Check uniqueness
print("Unique towers:", df['Site_Name'].nunique())
print("Unique cells:", df['Cell_name'].nunique())
print("Duplicate cells:", len(df) - df['Cell_name'].nunique())

# Save cleaned data
df.to_excel('basesites_cleaned.xlsx', index=False)
```

## Troubleshooting

### "File not found" Error
- Verify file path in command: `python main.py --data /path/to/file.xlsx`
- Check file exists and has correct permissions
- Ensure path uses forward slashes or escaped backslashes

### "Tower not found" Error
- Verify tower name exactly matches `Site_Name` in Excel (case-sensitive)
- Use `List all available towers` option to see correct names
- Check for extra spaces or special characters

### "Missing columns" Error
- Verify all 6 required columns are present in Excel
- Check column names match exactly (case-sensitive)
- Ensure no hidden columns are interfering

### Analysis produces no results
- Verify data has geographic variety (towers not in single location)
- Check azimuth values are populated (not blank/null)
- Ensure tower type is `urbaine` or `rurale`
- Verify analysis range covers analyzed tower

## Data Privacy & Security

⚠️ **Important Considerations:**

- Tower location data is sensitive infrastructure information
- Restrict access to authorized personnel only
- Use encrypted storage for data files
- Do not share coordinates publicly
- Follow organizational data governance policies
- Comply with local telecommunications regulations

## Getting Your Data

### If you don't have a database yet:

1. **Start with sample data** (see Sample Data section above)
2. **Export from your network management system** (Nokia, Ericsson, etc.)
3. **Import from field survey data** (GPS waypoints, site surveys)
4. **Combine multiple sources** (manually merge Excel files)

### Format Conversion

If your data is in a different format:

**From CSV:**
```python
df = pd.read_csv('towers.csv')
df.to_excel('basesites.xlsx', index=False)
```

**From KML (Google Earth):**
```python
import gpxpy
import pandas as pd

# Parse KML and convert to DataFrame
# Then save as Excel
```

---

**Last Updated:** June 2024  
**Version:** 1.0
