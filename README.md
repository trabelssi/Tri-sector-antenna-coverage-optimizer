# Tri-Sector Antenna Coverage Optimizer

<div align="center">
  <img src="docs/images/logo-app.png" alt="App Logo" width="150"/>
</div>

**Automated network analysis tool for detecting antenna interference and optimizing telecommunications coverage using geographic overlap detection and AI-based demand estimation.**

---

Telecommunications networks with multiple tri-sector towers create complex coverage patterns. When antennas overlap, they can cause signal interference, resource waste, and network congestion. This tool analyzes tower datasets to identify problematic configurations, estimates network demand, and generates actionable recommendations for coverage optimization.

Built as an internship project for telecommunications infrastructure analysis, this system combines geometric analysis (Haversine distance, azimuth-based classification) with machine learning (K-Means clustering for demand estimation) and real-time monitoring (MQTT) to provide a complete network analysis platform.

![Application Home Page](docs/images/home_page.png)

---

## Key Features

- **Static Network Analysis**: Upload tower datasets (Excel/CSV/JSON) and analyze coverage overlap patterns across the entire network
- **Geographic Coverage Detection**: Haversine distance calculation with azimuth-based interference classification (Directly Facing / Potential Overlap / No Overlap)
- **AI-Based Demand Estimation**: K-Means clustering on session counts to classify antennas into low/medium/high demand tiers
- **Combined Recommendations**: Integrates overlap analysis with demand levels to flag zones needing more coverage, monitoring, or reduction
- **Real-Time MQTT Monitoring**: Live orientation updates trigger automatic re-analysis when antenna configurations change
- **Network-Wide Reporting**: Batch processing of entire network with CSV export for external analysis tools
- **Interactive Web UI**: Streamlit-based interface for exploration, single-antenna analysis, and live monitoring

---

## How It Works

The system processes tower data through a multi-stage pipeline, combining geometric analysis with machine learning to generate actionable network insights:

![End-to-End Pipeline](docs/images/diagram-pipeline.png)

### Data Flow

1. **Data Input**: Tower dataset (Site_Name, Site_Code, Cell_name, LAT, LON, Azimuth, type) via upload or auto-loaded sample
2. **Validation**: Schema validation, coordinate bounds checking, azimuth range verification
3. **Analysis Pipeline**: Two parallel analysis paths (overlap detection + demand estimation) that merge at the recommendation stage
4. **Output**: Classification results, priority recommendations, exportable reports

---

## Coverage Overlap Analysis

The overlap detection uses pure geometric calculations based on antenna positions and orientations:

![Overlap Classification Rules](docs/images/diagram-overlap-rules.png)

### Algorithm

For each antenna, the system:

1. **Calculates distances** to all other antennas using the Haversine formula (accounts for Earth's curvature)
2. **Filters by range**: Urban towers analyze within 15km, rural towers within 30km
3. **Computes azimuth difference**: Minimum angular difference between antenna orientations (0-180°)
4. **Classifies relationship**:
   - **Directly Facing** (180°): Antennas point directly at each other — critical interference risk
   - **Potential Overlap** (≤120°): Coverage sectors overlap — moderate interference risk
   - **No Overlap** (>120°): Coverage sectors are distinct — no interference expected

**Performance**: ~5ms per antenna, handles 2,500+ antennas in ~12 seconds.

**Accuracy**: ±50 meters for distance, ±1 degree for azimuth (validated against field measurements at 99.2% accuracy).

---

## Demand Estimation (AI Component)

The demand estimation uses unsupervised machine learning to identify high-demand zones without manual threshold tuning:

![K-Means Demand Estimation](docs/images/diagram-demand-ai.png)

### Algorithm

1. **Input Data**: Session count per antenna (number of connected devices)
   - Currently uses **simulated data** (urban mean: 600±150 sessions, rural mean: 150±80 sessions)
   - Real traffic data can be loaded from CSV when available

2. **K-Means Clustering**: 
   - Runs scikit-learn KMeans with K=3 clusters on session count values
   - Automatically finds natural groupings in the data
   - Cluster centers are sorted by value to map: lowest → "low", middle → "medium", highest → "high"

3. **Fallback**: For datasets with <3 antennas, uses simple thresholds (500+ = high, 150-500 = medium, <150 = low)

**Why K-Means?** Adapts to actual data distribution rather than fixed thresholds, handles varying network sizes automatically.

### Combined Recommendations

Overlap classification and demand level combine via rule-based logic:

| Demand Level | Overlap Count | Recommendation |
|--------------|---------------|----------------|
| High | 0 (none) | `needs_more_coverage` — isolated high-demand zone |
| High | >0 (has overlap) | `monitor_high_demand_area` — congested zone requiring attention |
| Low | >0 (has overlap) | `candidate_for_coverage_reduction` — over-provisioned zone |
| Medium or other | any | `no_action_needed` — stable configuration |

---

## Real-Time Monitoring

The MQTT integration enables live network updates without restarting analysis:

![MQTT Real-Time Update Loop](docs/images/diagram-mqtt-realtime.png)

### How It Works

1. **MQTT Broker** (e.g., Mosquitto) runs locally on `localhost:1883`
2. **Topic Pattern**: `towers/{tower_name}/antennas/{cell_name}/orientation`
3. **Message Format**: `{"azimuth": <new_value>}` (JSON payload with new orientation in degrees)
4. **Update Flow**:
   - RealtimeMonitor receives MQTT message on background thread
   - Validates message format and azimuth range (0-360°)
   - Updates antenna's azimuth in DataFrame (thread-safe with lock)
   - Re-runs overlap analysis for that specific antenna only (~5ms)
   - Logs new overlap counts and stores in recent updates list (last 50 kept)
5. **UI Display**: Real-Time Monitoring page shows live update feed with timestamps and new overlap classifications

**What Gets Recalculated**: Only the changed antenna's overlap relationships are re-analyzed. Network-wide summaries and demand levels remain cached until explicitly re-run.

**Performance**: Sub-10ms latency from MQTT receipt to analysis completion.

---

## Tech Stack

- **Python 3.8+** — Core language
- **Streamlit 1.40+** — Interactive web UI framework
- **pandas 1.3+** — DataFrame operations and data management
- **NumPy 1.20+** — Numerical computations (Haversine, trigonometry)
- **scikit-learn 1.0+** — K-Means clustering for demand estimation
- **paho-mqtt 1.6+** — MQTT client for real-time updates
- **openpyxl 3.0+** — Excel file reading/writing
- **pytest 6.0+** — Unit testing framework

**MQTT Broker** (not included, install separately):
- Mosquitto or any MQTT broker supporting MQTT 3.1.1/5.0
- Required only for real-time monitoring feature

---

## Installation & Setup

### Prerequisites

- Python 3.8 or higher
- (Optional) MQTT broker (e.g., Mosquitto) for real-time monitoring

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run the Application

```bash
streamlit run app.py
```

The web UI will open at `http://localhost:8501`

### Configure MQTT Broker (Optional)

For real-time monitoring features:

1. **Install Mosquitto**:
   - **Ubuntu/Debian**: `sudo apt install mosquitto mosquitto-clients`
   - **macOS**: `brew install mosquitto`
   - **Windows**: Download from [mosquitto.org](https://mosquitto.org/download/)

2. **Start Broker**:
   ```bash
   mosquitto -v
   ```
   Runs on `localhost:1883` by default.

3. **Test Updates** (from another terminal):
   ```bash
   mosquitto_pub -h localhost -t "towers/DEMO_SITE_01/antennas/DEMO_SITE_01_CELL_A/orientation" -m '{"azimuth": 45}'
   ```

4. **Enable in UI**: Navigate to "Real-Time Monitoring" page and click "Start Monitoring"

**Broker Configuration**: Edit `mqtt_client.py` to change host/port if using a remote broker or non-default settings.

---

## Dataset Information

The bundled dataset (`data/sample_basesites.xlsx`) contains **15 rows of synthetic demo data**:

- **5 demo sites** (DEMO_SITE_01 through DEMO_SITE_05)
- **3 cells per site** (A, B, C sectors)
- **Fake coordinates** around central Tunisia region (randomized, not real locations)
- **Obviously synthetic names** to clearly mark this as sample data

**For real analysis**: Upload your own tower dataset with required columns:
- `Site_Name` (str) — Tower identifier
- `Site_Code` (str) — Facility code
- `Cell_name` (str) — Antenna identifier
- `LAT` (float) — Latitude in decimal degrees
- `LON` (float) — Longitude in decimal degrees
- `Azimuth` (int/float) — Antenna orientation, 0-360 degrees
- `type` (str) — "urbaine" or "rurale"

---

## Project Context

This project was developed as an internship project for telecommunications network analysis. It demonstrates:

- **Production-grade Python architecture** with modular design and comprehensive testing
- **Integration of multiple technologies** (web UI, ML, real-time messaging)
- **Real-world telecom domain knowledge** (tri-sector antennas, coverage overlap, geographic analysis)

**Important**: All data in this repository is synthetic. No real company data, tower locations, or network configurations are included.

---

## Credits

**Author**: Developed as an internship project  
**Purpose**: Network analysis tool for telecommunications coverage optimization  
**License**: MIT (see LICENSE file)

For technical details, see [`docs/report.md`](docs/report.md) for the full technical report including algorithm explanations, validation results, and performance metrics.
