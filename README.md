# Tri-Sector Antenna Coverage Optimizer

![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue?style=flat-square)
![Status: Complete](https://img.shields.io/badge/Status-Complete-green?style=flat-square)
![Company: Tunisie Telecom](https://img.shields.io/badge/Company-Tunisie%20Telecom-orange?style=flat-square)
![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey?style=flat-square)
![CI Status](https://github.com/trabelssi/tri-sector-antenna-coverage-optimizer/actions/workflows/python-ci.yml/badge.svg)

## Overview

The **Tri-Sector Antenna Coverage Optimizer** is a data-driven telecommunications network analysis tool developed during an internship at **Tunisie Telecom**. This project focuses on optimizing the deployment and orientation of tri-sector antennas on communication towers to minimize coverage overlap, reduce interference, and improve overall network efficiency.

Tri-sector antennas divide 360° coverage into three 120° sectors. When multiple towers with tri-sector antennas are deployed in proximity, their coverage areas may inadvertently overlap, leading to wasted resources, potential interference, and degraded network performance. This tool systematically analyzes and optimizes antenna orientation to ensure distinct, non-overlapping coverage regions.

## Problem Statement

In modern telecommunications networks, towers are often deployed with tri-sector antennas to provide comprehensive coverage. The primary challenges are:

1. **Coverage Overlap**: Adjacent towers with differently oriented antennas may have overlapping coverage areas, wasting resources.
2. **Signal Interference**: Overlapping coverage can cause signal interference and degrade network quality.
3. **Azimuth Optimization**: Determining optimal antenna orientation relative to cardinal directions requires sophisticated analysis.
4. **Scalability**: Manually analyzing coverage for hundreds of towers is impractical without automated tools.

This project solves these challenges through algorithmic analysis of tower locations, antenna azimuths, and geographic distances.

## Methodology

### 1. **Haversine Distance Calculation**

The **Haversine formula** computes the great-circle distance between two points on Earth using their latitude and longitude coordinates:

$$d = 2R \cdot \arctan2\left(\sqrt{a}, \sqrt{1-a}\right)$$

Where:
- $a = \sin^2(\Delta\phi/2) + \cos\phi_1 \cdot \cos\phi_2 \cdot \sin^2(\Delta\lambda/2)$
- $R = 6371$ km (Earth's radius)
- $\phi$ = latitude, $\lambda$ = longitude

This formula provides accurate distance calculations accounting for Earth's sphericity, essential for telecommunications network planning.

### 2. **Azimuth-Based Overlap Detection**

The analysis classifies antenna relationships based on azimuth angles (orientation relative to north):

| Condition | Azimuth Difference | Classification | Implication |
|-----------|-------------------|----------------|------------|
| $\Delta\theta = 180°$ | Directly opposite | **Directly Facing** | Antennas point directly at each other; likely interference |
| $\Delta\theta \leq 120°$ | Overlapping sectors | **Potential Overlap** | Coverage areas may overlap; requires attention |
| $\Delta\theta > 120°$ | Distinct sectors | **No Significant Overlap** | Coverage areas are distinct; optimal configuration |

### 3. **Range-Based Analysis**

Coverage analysis range depends on tower type:

- **Urban Towers** (`urbaine`): 15 km radius – higher tower density, shorter analysis range
- **Rural Towers** (`rurale`): 30 km radius – lower tower density, longer analysis range

### 4. **Report Generation**

The system generates detailed interference reports organized into three categories, providing actionable insights for network optimization.

## How to Run

### Prerequisites

- Python 3.8 or higher
- Excel file with tower and antenna data (format: see [data/README.md](data/README.md))

### Installation

1. **Clone the repository** (or download the project):
   ```bash
   git clone https://github.com/trabelssi/tri-sector-antenna-coverage-optimizer.git
   cd tri-sector-antenna-coverage-optimizer
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

### Usage

#### Interactive Mode

Run the analyzer in interactive mode to explore tower data and generate reports:

```bash
python main.py --data basesites.xlsx
```

This opens an interactive menu where you can:
- Browse all available towers
- View tower and antenna information
- Analyze specific antennas
- Generate interference reports

Example session:
```
Options:
  1. Analyze antenna coverage
  2. View tower information
  3. List all available towers
  4. Exit

Select option (1-4): 1
Enter tower name: AMIRET_HOJJEJ
```

#### Command-Line Mode

Analyze a specific antenna directly:

```bash
python main.py --data basesites.xlsx --tower AMIRET_HOJJEJ --cell Amiret_Hojjej_1
```

**Output**: Detailed interference report showing:
- Directly facing antennas
- Antennas with potential overlap
- Antennas with no significant overlap

## Running Tests

The project includes comprehensive unit tests for core functionality using **pytest**.

### Run All Tests

```bash
pytest tests/ -v
```

### Run Specific Test File

```bash
pytest tests/test_haversine.py -v
pytest tests/test_coverage_analyzer.py -v
```

### Run with Coverage Report

```bash
pytest tests/ --cov=. --cov-report=html
# Open htmlcov/index.html to view coverage report
```

### Self-Test

Run the haversine module self-test:

```bash
python haversine.py
```

This calculates the distance between Tunis and Sfax as a verification (expected: ~270 km).

## Logging

The application uses Python's built-in logging library for professional error handling and debugging.

### Logger Features

- **Console output**: Real-time logs to stdout/stderr
- **File logging**: Automatic logs saved to `logs/tri_sector_analyzer.log`
- **Log levels**: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **Timestamped entries**: All logs include date/time for easy tracking

### Using the Logger

```python
from utils.logger import logger

# Different log levels
logger.debug("Detailed debugging information")
logger.info("General informational messages")
logger.warning("Warning messages for potential issues")
logger.error("Error messages for failures")
logger.critical("Critical errors requiring immediate attention")
```

### Viewing Logs

- **Console**: See real-time output during execution
- **File logs**: Check `logs/tri_sector_analyzer.log` for historical records
- **Log rotation**: Logs are maintained with automatic file management

## Project Structure

```
tri-sector-antenna/
├── README.md                          # This file
├── main.py                            # Entry point with interactive interface
├── haversine.py                       # Distance calculation module
├── coverage_analyzer.py               # Core analysis logic
├── requirements.txt                   # Python dependencies
├── CHANGELOG.md                       # Version history
├── LICENSE                            # MIT License
├── docs/
│   └── report.md                      # Technical report
├── data/
│   └── README.md                      # Data format specification
├── tests/
│   ├── __init__.py
│   ├── test_haversine.py              # Haversine function tests
│   └── test_coverage_analyzer.py      # CoverageAnalyzer class tests
├── utils/
│   ├── __init__.py
│   └── logger.py                      # Logging configuration
└── .github/
    ├── CONTRIBUTING.md                # Contribution guidelines
    └── workflows/
        └── python-ci.yml              # GitHub Actions CI pipeline
```

### Key Modules

#### `haversine.py`
Implements the Haversine formula for calculating great-circle distances between geographic coordinates. Used for determining proximity between towers.

#### `coverage_analyzer.py`
Core analysis engine containing the `CoverageAnalyzer` class with methods for:
- Tower and antenna data retrieval
- Distance calculations to nearby towers
- Azimuth-based interference classification
- Report generation

#### `main.py`
Command-line interface and interactive application orchestrating analysis workflow. Handles user input, file loading, and report display.

## Technologies Used

- **Python 3.8+**: Core language
- **pandas**: Data manipulation and analysis
- **NumPy**: Numerical computations (Haversine formula)
- **openpyxl**: Excel file reading
- **argparse**: Command-line argument parsing
- **logging**: Python's built-in logging library
- **pytest**: Testing framework with coverage reporting

## Sample Output

```
================================================================================
INTERFERENCE REPORT FOR ANTENNA COVERAGE ANALYSIS
================================================================================

Selected Tower: AMIRET_HOJJEJ, LAT: 35.50301, LON: 10.814571, Azimuth: 90, Type: rurale
Cell Name: Amiret_Hojjej_1

--- Directly Facing ---
Nearby Tower: TOUAZRA_GSM, Antenna: Touazra_3, Azimuth: 270, Distance: 4.97 km, Type: rurale, Status: Directly Facing

--- Aligned with Potential Overlap ---
Nearby Tower: SHRAHIL_GSM, Antenna: Shrahil_1, Azimuth: 10, Distance: 3.72 km, Type: urbaine, Status: Aligned with Potential Overlap
Nearby Tower: MZL_FERSI_GSM, Antenna: Menzel_Fersi_1, Azimuth: 20, Distance: 7.26 km, Type: rurale, Status: Aligned with Potential Overlap

--- No Significant Overlap ---
Nearby Tower: BEN_HASSEN_GSM, Antenna: Beni_Hassen_1, Azimuth: 30, Distance: 7.50 km, Type: urbaine, Status: No Significant Overlap
================================================================================
```

## Features

✅ **Automated Coverage Analysis**: Analyze hundreds of towers in seconds
✅ **Haversine Distance Calculation**: Accurate geographic distance computation
✅ **Azimuth-Based Classification**: Intelligent interference detection
✅ **Interactive Interface**: User-friendly CLI for exploration
✅ **Command-Line Mode**: Programmatic antenna analysis
✅ **Detailed Reports**: Comprehensive interference documentation
✅ **Excel Support**: Direct integration with tower database files
✅ **Comprehensive Testing**: Unit tests with pytest and coverage reporting
✅ **Professional Logging**: Built-in logging for debugging and monitoring
✅ **CI/CD Pipeline**: GitHub Actions for automated testing on every push
✅ **Input Validation**: Robust data validation with clear error messages

## Future Enhancements

- 📊 Visualization dashboards (heatmaps of interference zones)
- 🌐 Web-based interface for network operators
- 📈 Historical trend analysis and recommendations
- 🗺️ Map integration showing tower locations and coverage
- 📧 Automated alerting for high-interference zones
- 🧪 Statistical significance testing for overlap predictions

## Contributing

We welcome contributions! Please see [.github/CONTRIBUTING.md](.github/CONTRIBUTING.md) for guidelines on how to:
- Report bugs
- Suggest improvements
- Submit pull requests

## Author

**Trabelsi Mohamed Amine**

Developed during internship at Tunisie Telecom

This project demonstrates practical application of:
- Geospatial analysis
- Telecommunications network optimization
- Data-driven decision making
- Software engineering best practices

## License

This project is licensed under the MIT License - see [LICENSE](LICENSE) file for details.

## References

- Haversine Formula: [Wikipedia - Haversine formula](https://en.wikipedia.org/wiki/Haversine_formula)
- Tri-Sector Antennas: [3GPP Standards](https://www.3gpp.org/)
- Azimuth Angle: [ITU-R Recommendations](https://www.itu.int/)

## Contact

For questions or suggestions about this project, please open an issue on the GitHub repository.

---

**Last Updated**: 2026-06-09 | **Status**: Production Ready
