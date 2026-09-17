"""
Tri-Sector Antenna Coverage Optimizer - Streamlit Web UI

This is the web interface for the Tri-Sector Antenna Coverage Optimizer.
It provides an interactive dashboard for analyzing tower coverage, 
running network-wide analysis, and monitoring real-time updates.

Author: Internship Project - Tunisie Telecom
"""

import streamlit as st
from pathlib import Path
import tempfile
import textwrap
import base64
from data_loader import load_data
from coverage_analyzer import CoverageAnalyzer

# Helper function to load and encode image to base64
def load_image_as_base64(image_path):
    """Load image file and return as base64 data URI"""
    with open(image_path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    return f"data:image/png;base64,{data}"

# CSS loader function
def load_css():
    """Load external CSS file"""
    css_file = Path("assets/style.css")
    if css_file.exists():
        with open(css_file) as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# Page configuration - MUST BE FIRST
st.set_page_config(
    page_title="Tri-Sector Antenna Coverage Optimizer",
    page_icon="assets/images/App logo.png",  # App logo as favicon
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load CSS after page config
load_css()

# Load logo as base64
logo_base64 = load_image_as_base64("assets/images/App logo.png")

# Custom Header Bar (minimal - just Deploy button and user icon)
st.markdown(f"""
<div class="custom-header">
    <div class="header-left">
    </div>
    <div class="header-right">
        <button class="deploy-button">Deploy</button>
        <div class="user-icon">👤</div>
    </div>
</div>
""", unsafe_allow_html=True)

# Initialize session state for analyzer if not present
if "analyzer" not in st.session_state:
    st.session_state.analyzer = None
if "data_loaded" not in st.session_state:
    st.session_state.data_loaded = False
if "dataset_info" not in st.session_state:
    st.session_state.dataset_info = {}

# Data loading section (always visible at top before navigation)
# Wrap in glass card for Home page only
if "current_page" not in st.session_state:
    st.session_state.current_page = "Home"

# Load Tower vs Cell decorative image
tower_vs_cell_image = load_image_as_base64("assets/images/Tower_vs_cell.jpg")

# Load file type icons
excel_icon = load_image_as_base64("assets/images/excel_icon.png")
csv_icon = load_image_as_base64("assets/images/csv_icon.png")

with st.container():
    st.markdown("### Data Management")
    
    # Check if default dataset exists
    default_path = Path("data/sample_basesites.xlsx")
    default_exists = default_path.exists()
    
    # Display file type icons above uploader
    st.markdown(f"""
        <div style="text-align: center; margin: 1.5rem 0 1rem 0;">
            <div style="display: inline-flex; align-items: center; gap: 2rem;">
                <img src="{excel_icon}" style="width: 64px; height: 64px; filter: drop-shadow(0 0 10px rgba(33, 115, 70, 0.7)) drop-shadow(0 0 20px rgba(33, 115, 70, 0.4));" alt="Excel">
                <span style="color: #8B949E; font-size: 2rem; font-weight: 300;">+</span>
                <img src="{csv_icon}" style="width: 80px; height: 80px; filter: drop-shadow(0 0 10px rgba(0, 217, 255, 0.6)) drop-shadow(0 0 20px rgba(0, 217, 255, 0.3));" alt="CSV">
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # File uploader
    uploaded_file = st.file_uploader(
        "Upload tower dataset",
        type=["xlsx", "xls", "csv", "json"],
        help="Upload a file containing tower and antenna data with required columns: Site_Name, Site_Code, Cell_name, LAT, LON, Azimuth, type",
        label_visibility="visible"
    )

# Load from uploaded file or default
data_source = None
if uploaded_file is not None:
    data_source = ("upload", uploaded_file)
elif default_exists and not st.session_state.data_loaded:
    data_source = ("default", default_path)

# Process data loading
if data_source is not None:
    source_type, source = data_source
    
    try:
        with st.spinner("Loading and validating dataset..."):
            # Handle uploaded file (needs to be saved to temp file for load_data to read)
            if source_type == "upload":
                # Create temp file with proper suffix based on uploaded file name
                suffix = Path(uploaded_file.name).suffix
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
                    tmp_file.write(uploaded_file.getvalue())
                    tmp_path = tmp_file.name
                
                df = load_data(tmp_path)
                
                # Clean up temp file
                Path(tmp_path).unlink()
                
                source_name = uploaded_file.name
            else:
                # Load from default path
                df = load_data(str(default_path))
                source_name = str(default_path)
            
            # Create analyzer
            analyzer = CoverageAnalyzer(df)
            
            # Store in session state
            st.session_state.analyzer = analyzer
            st.session_state.data_loaded = True
            st.session_state.dataset_info = {
                "source": source_name,
                "total_rows": len(df),
                "total_towers": df["Site_Name"].nunique(),
                "total_cells": df["Cell_name"].nunique(),
            }
            
            # Success message with metrics
            st.success(f"Dataset loaded successfully from: **{source_name}**")
            
            # Display key metrics in simplified cards with decorative glyphs
            col1, col2, col3 = st.columns(3)
            
            # Decorative bar chart SVG glyph
            bar_glyph_svg = """<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/></svg>"""
            
            with col1:
                st.markdown(f"""
                    <div class="metric-card-simple">
                        <div class="metric-content">
                            <div class="metric-glyph">{bar_glyph_svg}</div>
                            <div class="metric-number">{st.session_state.dataset_info['total_rows']}</div>
                            <div class="metric-glyph">{bar_glyph_svg}</div>
                        </div>
                        <div class="metric-caption">TOTAL ROWS</div>
                    </div>
                """, unsafe_allow_html=True)
            
            with col2:
                st.markdown(f"""
                    <div class="metric-card-simple">
                        <div class="metric-content">
                            <div class="metric-glyph">{bar_glyph_svg}</div>
                            <div class="metric-number">{st.session_state.dataset_info['total_towers']}</div>
                            <div class="metric-glyph">{bar_glyph_svg}</div>
                        </div>
                        <div class="metric-caption">TOWERS</div>
                    </div>
                """, unsafe_allow_html=True)
            
            with col3:
                st.markdown(f"""
                    <div class="metric-card-simple">
                        <div class="metric-content">
                            <div class="metric-glyph">{bar_glyph_svg}</div>
                            <div class="metric-number">{st.session_state.dataset_info['total_cells']}</div>
                            <div class="metric-glyph">{bar_glyph_svg}</div>
                        </div>
                        <div class="metric-caption">CELLS</div>
                    </div>
                """, unsafe_allow_html=True)
    
    except FileNotFoundError as e:
        st.error(f"**File not found:** {e}")
    except ValueError as e:
        st.error(f"**Data validation error:** {e}")
    except Exception as e:
        st.error(f"**Error loading dataset:** {e}")

st.markdown("---")

# Sidebar navigation with icons
# Add logo and title at the top of sidebar (on same line)
st.sidebar.markdown(f"""
    <div style="display: flex; align-items: center; gap: 0.75rem; padding: 0.75rem; border-bottom: 1px solid #30363D; margin-bottom: 1rem; margin-top: -4rem;">
        <img src="{logo_base64}" style="height: 45px; width: auto; flex-shrink: 0;" alt="App Logo">
        <h3 style="color: #00D9FF; font-size: 0.85rem; font-weight: 600; margin: 0; line-height: 1.2;">
            Tri-Sector Antenna Coverage Optimizer
        </h3>
    </div>
""", unsafe_allow_html=True)

# Navigation items with Material Symbols icons
nav_items = [
    ("Home", ":material/home:"),
    ("Analyze Antenna Coverage", ":material/cell_tower:"),
    ("Tower Information", ":material/apartment:"),
    ("All Towers", ":material/bar_chart:"),
    ("Network Analysis & Reporting", ":material/trending_up:"),
    ("Real-Time Monitoring", ":material/monitor_heart:")
]

# Use session state to track selected page
if "selected_page" not in st.session_state:
    st.session_state.selected_page = "Home"

# Create navigation buttons with native icon support
for label, icon in nav_items:
    is_selected = st.session_state.selected_page == label
    
    if st.sidebar.button(
        label,
        icon=icon,
        key=f"nav_{label}",
        use_container_width=True,
        type="primary" if is_selected else "secondary"
    ):
        st.session_state.selected_page = label
        st.rerun()

page_name = st.session_state.selected_page

st.sidebar.markdown("---")
st.sidebar.markdown("""
    <div class="project-overview-card">
        <h4>About</h4>
        <p>
            <strong>Tri-Sector Antenna Coverage Optimizer</strong><br/>
            <em>Developed at Tunisie Telecom</em>
        </p>
        <p>
            Analyzes network coverage, detects interference, and provides AI-based demand estimation.
        </p>
    </div>
""", unsafe_allow_html=True)

# Load and apply background image globally for all pages
background_image_base64 = load_image_as_base64("assets/images/background-image.jpg")

st.markdown(f"""
    <style>
    /* Apply background image to main app container - fixed so sidebar and content share same background */
    .stApp {{
        background-color: #0b1319;
        background-image: 
            linear-gradient(rgba(11, 19, 25, 0.70), rgba(11, 19, 25, 0.70)),
            url('{background_image_base64}');
        background-size: 100% auto;
        background-attachment: fixed;
        background-position: top center;
        background-repeat: no-repeat;
    }}
    
    /* Apply same background to sidebar - fixed to match main content */
    section[data-testid="stSidebar"] {{
        background-color: #0b1319;
        background-image: 
            linear-gradient(rgba(11, 19, 25, 0.70), rgba(11, 19, 25, 0.70)),
            url('{background_image_base64}');
        background-size: 100% auto;
        background-attachment: fixed;
        background-position: top center;
        background-repeat: no-repeat;
    }}
    
    /* Apply same background to custom header (Deploy button area) */
    .custom-header {{
        background-color: #0b1319;
        background-image: 
            linear-gradient(rgba(11, 19, 25, 0.70), rgba(11, 19, 25, 0.70)),
            url('{background_image_base64}');
        background-size: 100% auto;
        background-attachment: fixed;
        background-position: top center;
        background-repeat: no-repeat;
        border-bottom: 1px solid rgba(48, 54, 61, 0.5);
    }}
    </style>
""", unsafe_allow_html=True)

# Main content area
if page_name == "Home":
    # Hero section with background image (expanded, no effects)
    hero_image_base64 = load_image_as_base64("assets/images/hero-bg-color.jpg")
    
    # Inject hero CSS with base64 image
    st.markdown(f"""
        <style>
        .hero-banner {{
            background-image: url('{hero_image_base64}');
            background-size: cover;
            background-position: center;
            background-repeat: no-repeat;
        }}
        </style>
    """, unsafe_allow_html=True)
    
    st.markdown("""
        <div class="hero-banner">
        </div>
    """, unsafe_allow_html=True)
    
    # About section - static image (expanded)
    about_image_base64 = load_image_as_base64("assets/images/About_home_page.jpg")
    st.markdown(f"""
        <div style="margin-bottom: 2rem;">
            <img src="{about_image_base64}" style="width: 100%; height: auto; max-height: 700px; object-fit: cover; border-radius: 12px; display: block;" alt="About This Tool">
        </div>
    """, unsafe_allow_html=True)

elif page_name == "Analyze Antenna Coverage":
    st.markdown("""
        <div style="
            background: linear-gradient(135deg, rgba(30, 41, 59, 0.6) 0%, rgba(15, 23, 42, 0.8) 100%);
            border: 1px solid #30363D;
            border-radius: 12px;
            padding: 2rem;
            margin-bottom: 2rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);">
            <h3 style="color: #00D9FF; margin: 0 0 0.5rem 0; font-size: 1.5rem;">Analyze Antenna Coverage</h3>
            <p style="color: #8B949E; margin: 0; font-size: 0.95rem;">Examine specific antennas for interference patterns and nearby towers</p>
        </div>
    """, unsafe_allow_html=True)
    
    # Check if data is loaded
    if not st.session_state.data_loaded or st.session_state.analyzer is None:
        st.markdown("""
            <div style="
                background: linear-gradient(135deg, rgba(247, 129, 102, 0.15) 0%, rgba(247, 129, 102, 0.05) 100%);
                border: 1px solid rgba(247, 129, 102, 0.3);
                border-radius: 8px;
                padding: 1.5rem;
                margin: 1.5rem 0;">
                <div style="color: #F78166; font-weight: 500; font-size: 1rem;">No Dataset Loaded</div>
                <div style="color: #8B949E; margin-top: 0.5rem; font-size: 0.9rem;">Please load a dataset first using the file uploader above.</div>
            </div>
        """, unsafe_allow_html=True)
    else:
        analyzer = st.session_state.analyzer
        
        # Tower selection in styled container
        st.markdown("""
            <div style="
                background: linear-gradient(135deg, rgba(30, 41, 59, 0.5) 0%, rgba(15, 23, 42, 0.7) 100%);
                border: 1px solid rgba(0, 217, 255, 0.2);
                border-radius: 10px;
                padding: 1.5rem;
                margin-bottom: 1.5rem;">
                <div style="color: #00D9FF; font-weight: 600; font-size: 1.1rem; margin-bottom: 1rem;">Tower Selection</div>
            </div>
        """, unsafe_allow_html=True)
        
        tower_list = sorted(analyzer.df["Site_Name"].unique())
        selected_tower = st.selectbox(
            "Select Tower",
            options=tower_list,
            help="Choose a tower to analyze"
        )
        
        if selected_tower:
            # Get tower info to populate cell dropdown
            tower_info = analyzer.get_tower_info(selected_tower)
            
            if tower_info and tower_info.get("cells"):
                # Cell selection
                cell_list = sorted(tower_info["cells"])
                selected_cell = st.selectbox(
                    "Select Cell",
                    options=cell_list,
                    help="Choose a specific cell (antenna) to analyze"
                )
                
                # Options in styled container
                st.markdown("""
                    <div style="margin: 1.5rem 0 1rem 0;">
                        <div style="color: #00D9FF; font-weight: 600; font-size: 0.95rem; margin-bottom: 0.75rem;">Analysis Options</div>
                    </div>
                """, unsafe_allow_html=True)
                
                analyze_all = st.checkbox(
                    "Analyze all cells for this tower",
                    help="Run analysis for all cells instead of just the selected one"
                )
                
                # Analyze button
                if st.button("Analyze Coverage", type="primary", use_container_width=True):
                    if analyze_all:
                        # Analyze all cells
                        st.markdown(f"""
                            <div style="
                                background: linear-gradient(135deg, rgba(30, 41, 59, 0.6) 0%, rgba(15, 23, 42, 0.8) 100%);
                                border-left: 4px solid #00D9FF;
                                border-radius: 8px;
                                padding: 1.5rem;
                                margin: 1.5rem 0;">
                                <h4 style="color: #00D9FF; margin: 0 0 0.5rem 0;">Analysis Results for All Cells - {selected_tower}</h4>
                                <p style="color: #8B949E; margin: 0; font-size: 0.9rem;">Analyzing {len(cell_list)} cells...</p>
                            </div>
                        """, unsafe_allow_html=True)
                        
                        with st.spinner(f"Analyzing {len(cell_list)} cells..."):
                            for cell in cell_list:
                                st.markdown(f"""
                                    <div style="
                                        color: #00D9FF; 
                                        font-weight: 600; 
                                        font-size: 1.05rem; 
                                        margin: 1.5rem 0 0.75rem 0;
                                        padding-bottom: 0.5rem;
                                        border-bottom: 1px solid rgba(0, 217, 255, 0.3);">
                                        Cell: {cell}
                                    </div>
                                """, unsafe_allow_html=True)
                                report = analyzer.generate_report(selected_tower, cell)
                                st.code(report, language="text")
                                st.markdown("---")
                    else:
                        # Analyze single cell
                        st.markdown(f"""
                            <div style="
                                background: linear-gradient(135deg, rgba(30, 41, 59, 0.6) 0%, rgba(15, 23, 42, 0.8) 100%);
                                border-left: 4px solid #00D9FF;
                                border-radius: 8px;
                                padding: 1.5rem;
                                margin: 1.5rem 0;">
                                <h4 style="color: #00D9FF; margin: 0;">Analysis Results - {selected_tower} / {selected_cell}</h4>
                            </div>
                        """, unsafe_allow_html=True)
                        
                        with st.spinner("Generating interference report..."):
                            report = analyzer.generate_report(selected_tower, selected_cell)
                            st.code(report, language="text")
            else:
                st.markdown("""
                    <div style="
                        background: linear-gradient(135deg, rgba(247, 129, 102, 0.15) 0%, rgba(247, 129, 102, 0.05) 100%);
                        border: 1px solid rgba(247, 129, 102, 0.3);
                        border-radius: 8px;
                        padding: 1.5rem;
                        margin: 1.5rem 0;">
                        <div style="color: #F78166; font-weight: 500;">Error</div>
                        <div style="color: #8B949E; margin-top: 0.5rem;">No cells found for the selected tower.</div>
                    </div>
                """, unsafe_allow_html=True)

elif page_name == "Tower Information":
    st.markdown("""
        <div style="
            background: linear-gradient(135deg, rgba(30, 41, 59, 0.6) 0%, rgba(15, 23, 42, 0.8) 100%);
            border: 1px solid #30363D;
            border-radius: 12px;
            padding: 2rem;
            margin-bottom: 2rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);">
            <h3 style="color: #00D9FF; margin: 0 0 0.5rem 0; font-size: 1.5rem;">Tower Information</h3>
            <p style="color: #8B949E; margin: 0; font-size: 0.95rem;">View detailed information about individual towers and their cells</p>
        </div>
    """, unsafe_allow_html=True)
    
    # Check if data is loaded
    if not st.session_state.data_loaded or st.session_state.analyzer is None:
        st.markdown("""
            <div style="
                background: linear-gradient(135deg, rgba(247, 129, 102, 0.15) 0%, rgba(247, 129, 102, 0.05) 100%);
                border: 1px solid rgba(247, 129, 102, 0.3);
                border-radius: 8px;
                padding: 1.5rem;
                margin: 1.5rem 0;">
                <div style="color: #F78166; font-weight: 500; font-size: 1rem;">No Dataset Loaded</div>
                <div style="color: #8B949E; margin-top: 0.5rem; font-size: 0.9rem;">Please load a dataset first using the file uploader above.</div>
            </div>
        """, unsafe_allow_html=True)
    else:
        analyzer = st.session_state.analyzer
        
        # Tower selection in styled container
        st.markdown("""
            <div style="
                background: linear-gradient(135deg, rgba(30, 41, 59, 0.5) 0%, rgba(15, 23, 42, 0.7) 100%);
                border: 1px solid rgba(0, 217, 255, 0.2);
                border-radius: 10px;
                padding: 1.5rem;
                margin-bottom: 1.5rem;">
                <div style="color: #00D9FF; font-weight: 600; font-size: 1.1rem; margin-bottom: 1rem;">Tower Selection</div>
            </div>
        """, unsafe_allow_html=True)
        
        tower_list = sorted(analyzer.df["Site_Name"].unique())
        selected_tower = st.selectbox(
            "Select Tower",
            options=tower_list,
            key="tower_info_select",
            help="Choose a tower to view detailed information"
        )
        
        if selected_tower:
            # Get tower info
            tower_info = analyzer.get_tower_info(selected_tower)
            
            if tower_info:
                # Display tower name header
                st.markdown(f"""
                    <div style="
                        background: linear-gradient(135deg, rgba(30, 41, 59, 0.6) 0%, rgba(15, 23, 42, 0.8) 100%);
                        border-left: 4px solid #00D9FF;
                        border-radius: 8px;
                        padding: 1.5rem;
                        margin: 1.5rem 0 1rem 0;">
                        <h4 style="color: #00D9FF; margin: 0; font-size: 1.3rem;">{selected_tower}</h4>
                    </div>
                """, unsafe_allow_html=True)
                
                # Display key metrics in styled cards
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.markdown(f"""
                        <div style="
                            background: linear-gradient(135deg, rgba(30, 41, 59, 0.5) 0%, rgba(15, 23, 42, 0.7) 100%);
                            border: 1px solid rgba(0, 217, 255, 0.3);
                            border-radius: 10px;
                            padding: 1.5rem;
                            text-align: center;
                            box-shadow: 0 0 15px rgba(0, 217, 255, 0.15);">
                            <div style="color: #8B949E; font-size: 0.85rem; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 0.5rem;">Site Code</div>
                            <div style="color: #00D9FF; font-size: 1.5rem; font-weight: 700;">{tower_info["Site_Code"]}</div>
                        </div>
                    """, unsafe_allow_html=True)
                
                with col2:
                    st.markdown(f"""
                        <div style="
                            background: linear-gradient(135deg, rgba(30, 41, 59, 0.5) 0%, rgba(15, 23, 42, 0.7) 100%);
                            border: 1px solid rgba(0, 217, 255, 0.3);
                            border-radius: 10px;
                            padding: 1.5rem;
                            text-align: center;
                            box-shadow: 0 0 15px rgba(0, 217, 255, 0.15);">
                            <div style="color: #8B949E; font-size: 0.85rem; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 0.5rem;">Number of Cells</div>
                            <div style="color: #00D9FF; font-size: 1.5rem; font-weight: 700;">{tower_info["num_cells"]}</div>
                        </div>
                    """, unsafe_allow_html=True)
                
                with col3:
                    st.markdown(f"""
                        <div style="
                            background: linear-gradient(135deg, rgba(30, 41, 59, 0.5) 0%, rgba(15, 23, 42, 0.7) 100%);
                            border: 1px solid rgba(0, 217, 255, 0.3);
                            border-radius: 10px;
                            padding: 1.5rem;
                            text-align: center;
                            box-shadow: 0 0 15px rgba(0, 217, 255, 0.15);">
                            <div style="color: #8B949E; font-size: 0.85rem; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 0.5rem;">Coordinates</div>
                            <div style="color: #00D9FF; font-size: 1.1rem; font-weight: 600;">{tower_info['latitude']:.5f}, {tower_info['longitude']:.5f}</div>
                        </div>
                    """, unsafe_allow_html=True)
                
                # Display cell list in styled container
                st.markdown("""
                    <div style="
                        color: #00D9FF; 
                        font-weight: 600; 
                        font-size: 1.15rem; 
                        margin: 2rem 0 1rem 0;
                        padding-bottom: 0.5rem;
                        border-bottom: 2px solid rgba(0, 217, 255, 0.3);">
                        Cell List
                    </div>
                """, unsafe_allow_html=True)
                
                st.markdown(f"""
                    <div style="
                        background: linear-gradient(135deg, rgba(30, 41, 59, 0.5) 0%, rgba(15, 23, 42, 0.7) 100%);
                        border: 1px solid rgba(0, 217, 255, 0.2);
                        border-radius: 10px;
                        padding: 1.5rem;
                        margin-bottom: 1rem;">
                        <div style="color: #8B949E; margin-bottom: 1rem;">This tower has <span style="color: #00D9FF; font-weight: 600;">{tower_info['num_cells']}</span> cell(s):</div>
                    </div>
                """, unsafe_allow_html=True)
                
                # Display cells in a styled list
                for i, cell in enumerate(sorted(tower_info["cells"]), 1):
                    st.markdown(f"""
                        <div style="
                            background: linear-gradient(135deg, rgba(30, 41, 59, 0.4) 0%, rgba(15, 23, 42, 0.6) 100%);
                            border-left: 3px solid rgba(0, 217, 255, 0.5);
                            border-radius: 6px;
                            padding: 1rem 1.25rem;
                            margin-bottom: 0.75rem;
                            transition: all 0.2s ease;">
                            <span style="color: #00D9FF; font-weight: 600; margin-right: 0.75rem;">{i}.</span>
                            <span style="color: #E6EDF3; font-size: 0.95rem;">{cell}</span>
                        </div>
                    """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                    <div style="
                        background: linear-gradient(135deg, rgba(247, 129, 102, 0.15) 0%, rgba(247, 129, 102, 0.05) 100%);
                        border: 1px solid rgba(247, 129, 102, 0.3);
                        border-radius: 8px;
                        padding: 1.5rem;
                        margin: 1.5rem 0;">
                        <div style="color: #F78166; font-weight: 500;">Error</div>
                        <div style="color: #8B949E; margin-top: 0.5rem;">No information found for tower: {selected_tower}</div>
                    </div>
                """, unsafe_allow_html=True)

elif page_name == "All Towers":
    st.markdown("### All Towers")
    st.caption("Browse and search the complete tower inventory")
    st.markdown("")  # Add spacing
    
    # Check if data is loaded
    if not st.session_state.data_loaded or st.session_state.analyzer is None:
        st.warning("Please load a dataset first using the file uploader above.")
    else:
        analyzer = st.session_state.analyzer
        
        # Get unique tower names
        tower_list = sorted(analyzer.df["Site_Name"].unique())
        
        # Summary metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Towers", len(tower_list))
        with col2:
            st.metric("Total Cells", analyzer.df["Cell_name"].nunique())
        with col3:
            avg_cells = len(analyzer.df) / len(tower_list)
            st.metric("Avg Cells/Tower", f"{avg_cells:.1f}")
        
        st.markdown("---")
        
        # Display as searchable dataframe
        # Create a simple dataframe with tower names and some basic info
        with st.spinner("Loading tower data..."):
            tower_data = []
            for tower_name in tower_list:
                tower_info = analyzer.get_tower_info(tower_name)
                tower_data.append({
                    "Tower Name": tower_name,
                    "Site Code": tower_info["Site_Code"],
                    "Cells": tower_info["num_cells"],
                    "Latitude": f"{tower_info['latitude']:.5f}",
                    "Longitude": f"{tower_info['longitude']:.5f}"
                })
            
            # Convert to dataframe and display
            import pandas as pd
            towers_df = pd.DataFrame(tower_data)
            
            st.dataframe(
                towers_df,
                use_container_width=True,
                hide_index=True,
                height=500
            )

elif page_name == "Network Analysis & Reporting":
    st.markdown("### Network Analysis & Reporting")
    st.caption("Comprehensive network-wide analysis with AI-based demand estimation")
    st.markdown("")  # Add spacing
    
    # Check if data is loaded
    if not st.session_state.data_loaded or st.session_state.analyzer is None:
        st.warning("Please load a dataset first using the file uploader above.")
    else:
        analyzer = st.session_state.analyzer
        
        # Initialize session state for network analysis results if not present
        if "network_analysis_results" not in st.session_state:
            st.session_state.network_analysis_results = None
        
        # Info box
        with st.container():
            st.info("""
            **What this analysis does:**
            - Analyzes all antennas for interference patterns
            - Estimates network demand using AI clustering
            - Identifies priority zones needing coverage improvements
            - Generates comprehensive summary reports
            """)
        
        st.markdown("")
        
        # Run analysis buttons in columns
        col1, col2, col3 = st.columns([1, 1, 2])
        with col1:
            run_clicked = st.button("Run Analysis", type="primary", use_container_width=True)
        
        with col2:
            if st.session_state.network_analysis_results is not None:
                rerun_clicked = st.button("Re-run", use_container_width=True)
            else:
                rerun_clicked = False
        
        # Run analysis
        if run_clicked or rerun_clicked:
            with st.spinner("Running network-wide analysis... This may take 10-20 seconds."):
                # Import here to avoid issues at startup
                import report_generator
                
                # Run the analysis
                results = report_generator.run_full_network_analysis(analyzer)
                
                # Cache results in session state
                st.session_state.network_analysis_results = results
                
            st.success("Network analysis complete!")
            st.rerun()  # Refresh to show results
        
        # Show status
        if st.session_state.network_analysis_results is not None:
            st.info("Analysis results cached. Use navigation to switch pages without re-running.")
            
            # Display results
            results = st.session_state.network_analysis_results
            
            st.markdown("---")
            st.subheader("Network Analysis Results")
            
            # Summary statistics as metrics
            st.markdown("#### Summary Statistics")
            
            # Extract flagged_zones (list of dicts) and overlap_summary
            flagged_zones_list = results["flagged_zones"]
            overlap_summary = results["overlap_summary"]
            
            # Calculate stats from flagged_zones
            demand_counts = {"low": 0, "medium": 0, "high": 0}
            recommendation_counts = {
                "needs_more_coverage": 0,
                "monitor_high_demand_area": 0,
                "candidate_for_coverage_reduction": 0,
                "no_action_needed": 0
            }
            
            for zone in flagged_zones_list:
                demand_level = zone.get("demand_level", "unknown")
                if demand_level in demand_counts:
                    demand_counts[demand_level] += 1
                
                recommendation = zone.get("recommendation", "unknown")
                if recommendation in recommendation_counts:
                    recommendation_counts[recommendation] += 1
            
            # Display metrics
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Antennas", overlap_summary.get("total_antennas_analyzed", 0))
            with col2:
                st.metric("High Demand", demand_counts["high"])
            with col3:
                st.metric("Medium Demand", demand_counts["medium"])
            with col4:
                st.metric("Low Demand", demand_counts["low"])
            
            col5, col6, col7, col8 = st.columns(4)
            with col5:
                st.metric("Needs More Coverage", recommendation_counts["needs_more_coverage"])
            with col6:
                st.metric("Monitor High Demand", recommendation_counts["monitor_high_demand_area"])
            with col7:
                st.metric("Reduce Coverage", recommendation_counts["candidate_for_coverage_reduction"])
            with col8:
                st.metric("No Action Needed", recommendation_counts["no_action_needed"])
            
            # Priority recommendations table
            st.markdown("#### Priority Recommendations")
            
            # Filter and sort the list of dicts
            needs_more_coverage = [
                zone for zone in flagged_zones_list
                if zone.get("recommendation") == "needs_more_coverage"
            ]
            needs_more_coverage.sort(key=lambda x: x.get("session_count", 0), reverse=True)
            
            if len(needs_more_coverage) > 0:
                st.write(f"**{len(needs_more_coverage)} zone(s) need more coverage** (sorted by session count):")
                # Convert to DataFrame for display only
                import pandas as pd
                st.dataframe(
                    pd.DataFrame(needs_more_coverage),
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.success("No zones flagged as needing more coverage.")
            
            # Full report text in expander
            st.markdown("#### Full Report")
            with st.expander("View full report text"):
                st.text(results["summary_text"])
            
            # CSV export
            st.markdown("#### Export Data")
            
            # flagged_zones_list is already a list of dicts (the format export_flagged_zones_csv expects)
            # Use export_flagged_zones_csv to write to temp file, then read back
            import tempfile
            import report_generator
            from pathlib import Path
            
            with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv', newline='') as tmp_file:
                tmp_path = tmp_file.name
            
            # Call the real export function
            report_generator.export_flagged_zones_csv(flagged_zones_list, tmp_path)
            
            # Read the CSV bytes back
            csv_bytes = Path(tmp_path).read_bytes()
            
            # Clean up temp file
            Path(tmp_path).unlink()
            
            st.download_button(
                label="Download Flagged Zones CSV",
                data=csv_bytes,
                file_name="flagged_zones.csv",
                mime="text/csv",
                help="Download the flagged zones data as a CSV file"
            )
        else:
            st.info("Click 'Run Full Network Analysis' to generate the report.")

elif page_name == "Real-Time Monitoring":
    st.markdown("### Real-Time Monitoring")
    st.caption("Monitor live MQTT updates for antenna orientation changes")
    st.markdown("")  # Add spacing
    
    # Check if data is loaded
    if not st.session_state.data_loaded or st.session_state.analyzer is None:
        st.warning("Please load a dataset first using the file uploader above.")
    else:
        analyzer = st.session_state.analyzer
        
        # Check for deployment flag (disable monitoring if set)
        import os
        live_monitoring_disabled = os.environ.get("DISABLE_LIVE_MONITORING", "").lower() in ("true", "1", "yes")
        
        if live_monitoring_disabled:
            st.warning(
                "Real-time monitoring is disabled in this deployment.\n\n"
                "Live monitoring requires a reachable MQTT broker, which is not available "
                "in this environment. The monitoring feature is available when running locally "
                "with a configured broker."
            )
            st.info("All other features (coverage analysis, network reporting) remain fully functional.")
            # Don't show the rest of the monitoring UI
        else:
            # Initialize session state for monitor if not present
            if "monitor" not in st.session_state:
                st.session_state.monitor = None
            if "monitor_error" not in st.session_state:
                st.session_state.monitor_error = None
            
            st.write("Monitor live antenna orientation updates via MQTT and automatically re-analyze coverage when changes occur.")
            
            # Display current status
            if st.session_state.monitor is not None:
                st.success("Real-time monitoring is active")
                st.info("Listening for MQTT orientation updates in the background. Live updates will appear in the logs.")
            else:
                st.info("Monitoring not started. Click 'Start Monitoring' to begin.")
            
            # Show any previous connection error
            if st.session_state.monitor_error:
                st.warning(st.session_state.monitor_error)
            
            st.markdown("---")
            
            # Control buttons
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("Start Monitoring", type="primary", disabled=(st.session_state.monitor is not None)):
                    # Guard against duplicate start (same check as main.py)
                    if st.session_state.monitor is not None:
                        st.warning("Real-time monitoring is already running.")
                    else:
                        try:
                            # Import here to avoid issues at startup
                            from realtime_monitor import RealtimeMonitor
                            import socket
                            
                            # Test if broker is reachable before attempting connection
                            # This provides immediate feedback rather than waiting for async connection
                            try:
                                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                                sock.settimeout(2)
                                sock.connect(("localhost", 1883))
                                sock.close()
                                broker_reachable = True
                            except (ConnectionRefusedError, OSError, socket.timeout):
                                broker_reachable = False
                            
                            if not broker_reachable:
                                # Broker not reachable - fail gracefully with user-facing message
                                error_msg = (
                                    "Unable to connect to MQTT broker on localhost:1883\n\n"
                                    "Real-time monitoring requires a reachable MQTT broker (e.g., Mosquitto) "
                                    "running locally. Please ensure the broker is running and try again."
                                )
                                st.session_state.monitor_error = error_msg
                                st.warning(error_msg)
                            else:
                                # Broker is reachable, proceed with monitor start
                                # Build monitor instance
                                monitor = RealtimeMonitor(analyzer)
                                
                                # Start monitoring
                                monitor.start(blocking=False)
                                
                                # Store in session state
                                st.session_state.monitor = monitor
                                st.session_state.monitor_error = None
                                st.success("Real-time monitoring started successfully!")
                                st.rerun()
                            
                        except Exception as e:
                            # Catch any other unexpected errors
                            error_msg = f"Error starting monitoring: {e}"
                            st.session_state.monitor_error = error_msg
                            st.error(error_msg)
            
            with col2:
                if st.button("Stop Monitoring", disabled=(st.session_state.monitor is None)):
                    if st.session_state.monitor is not None:
                        try:
                            st.session_state.monitor.stop()
                            st.session_state.monitor = None
                            st.session_state.monitor_error = None
                            st.success("Monitoring stopped")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error stopping monitoring: {e}")
            
            # Recent updates section (only show if monitoring is active)
            if st.session_state.monitor is not None:
                st.markdown("---")
                st.subheader("Recent Updates")
                
                col_refresh, col_auto = st.columns([1, 3])
                
                with col_refresh:
                    if st.button("Refresh", help="Manually refresh the recent updates list"):
                        st.rerun()
                
                with col_auto:
                    # Auto-refresh only while monitoring is active
                    # Conservative 10-second interval to avoid hammering the app
                    st.info("Auto-refresh enabled (every 10 seconds)")
                
                # Auto-refresh at 10-second interval while monitoring active
                import time
                time.sleep(0.1)  # Small delay to ensure page is ready
                st.markdown(
                    '<meta http-equiv="refresh" content="10">',
                    unsafe_allow_html=True
                )
                
                # Get recent updates from monitor
                try:
                    recent_updates = st.session_state.monitor.get_recent_updates()
                    
                    if len(recent_updates) == 0:
                        st.info("No updates received yet. Waiting for MQTT messages...")
                    else:
                        st.write(f"**{len(recent_updates)} recent update(s)**")
                        
                        # Display as a table (most recent first)
                        import pandas as pd
                        
                        # Convert to DataFrame for display
                        updates_data = []
                        for update in reversed(recent_updates):  # Most recent first
                            updates_data.append({
                                "Time": update["timestamp"].strftime("%H:%M:%S"),
                                "Tower": update["tower_name"],
                                "Cell": update["cell_name"],
                                "New Azimuth": f"{update['new_azimuth']:.1f}°",
                                "Directly Facing": update["directly_facing"],
                                "Potential Overlap": update["potential_overlap"],
                                "No Overlap": update["no_overlap"]
                            })
                        
                        updates_df = pd.DataFrame(updates_data)
                        st.dataframe(updates_df, use_container_width=True, hide_index=True)
                
                except Exception as e:
                    st.error(f"Error retrieving updates: {e}")


# Footer
st.markdown("---")
st.caption("Tri-Sector Antenna Coverage Optimizer | Tunisie Telecom Internship Project")
