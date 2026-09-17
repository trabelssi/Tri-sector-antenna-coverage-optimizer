"""
Tri-Sector Antenna Coverage Optimizer - Main Script

This script provides an interactive interface for analyzing tri-sector antenna
coverage and detecting potential interference patterns. It uses the Haversine
formula to calculate distances between towers and analyzes azimuth angles to
determine coverage overlap relationships.

Author: Internship Project - Tunisie Telecom
"""

import argparse
import sys
from coverage_analyzer import CoverageAnalyzer
from data_loader import load_data
from utils.logger import logger


def display_tower_info(analyzer: CoverageAnalyzer, tower_name: str) -> None:
    """
    Display information about a tower and its antennas.

    Parameters
    ----------
    analyzer : CoverageAnalyzer
        Initialized CoverageAnalyzer instance
    tower_name : str
        Name of the tower to display information for
    """
    tower_info = analyzer.get_tower_info(tower_name)

    if not tower_info:
        logger.warning(f"Tower '{tower_name}' not found in the database.")
        return

    print(f"\n{'='*70}")
    print(f"Tower Information: {tower_name}")
    print(f"{'='*70}")
    print(f"Site Code: {tower_info['Site_Code']}")
    print(f"Latitude: {tower_info['latitude']}")
    print(f"Longitude: {tower_info['longitude']}")
    print(f"Number of Cells: {tower_info['num_cells']}")
    print(f"\nAvailable Cells:")
    for i, cell in enumerate(tower_info["cells"], 1):
        print(f"  {i}. {cell}")
    print(f"{'='*70}\n")


def interactive_mode(analyzer: CoverageAnalyzer) -> None:
    """
    Run the analyzer in interactive mode.

    Allows users to select towers and antennas, then generates
    interference reports.

    Parameters
    ----------
    analyzer : CoverageAnalyzer
        Initialized CoverageAnalyzer instance
    """
    from report_generator import run_full_network_analysis, print_priority_recommendations, export_flagged_zones_csv
    from realtime_monitor import RealtimeMonitor
    
    print("\n" + "=" * 70)
    print("TRI-SECTOR ANTENNA COVERAGE ANALYZER - INTERACTIVE MODE")
    print("=" * 70)

    monitor = None  # Track real-time monitor state

    while True:
        print("\nOptions:")
        print("  1. Analyze antenna coverage")
        print("  2. View tower information")
        print("  3. List all available towers")
        print("  4. Run full network analysis (overlap + AI demand estimation)")
        print("  5. Start real-time monitoring (MQTT)")
        print("  6. Exit")

        choice = input("\nSelect option (1-6): ").strip()

        if choice == "1":
            tower_name = input("Enter tower name (e.g., 'AMIRET_HOJJEJ'): ").strip()
            tower_info = analyzer.get_tower_info(tower_name)

            if not tower_info:
                logger.warning(f"Tower '{tower_name}' not found.")
                continue

            display_tower_info(analyzer, tower_name)

            # Select antenna
            cells = tower_info["cells"]
            print("Select a cell to analyze:")
            for i, cell in enumerate(cells, 1):
                print(f"  {i}. {cell}")
            print(f"  0. Analyze all cells")

            try:
                cell_choice = int(input("\nEnter cell number: ").strip())
                if cell_choice == 0:
                    # Analyze all cells
                    for cell in cells:
                        print(analyzer.generate_report(tower_name, cell))
                        print("\n" + "-" * 70 + "\n")
                elif 1 <= cell_choice <= len(cells):
                    cell_name = cells[cell_choice - 1]
                    print(analyzer.generate_report(tower_name, cell_name))
                else:
                    logger.warning("Invalid cell selection.")
            except ValueError:
                logger.warning("Please enter a valid number.")

        elif choice == "2":
            tower_name = input("Enter tower name: ").strip()
            display_tower_info(analyzer, tower_name)

        elif choice == "3":
            towers = sorted(analyzer.df["Site_Name"].unique())
            print(f"\n{'='*70}")
            print(f"Available Towers: {len(towers)} total")
            print(f"{'='*70}")
            for tower in towers:
                print(f"  • {tower}")
            print(f"{'='*70}\n")

        elif choice == "4":
            # Run full network analysis
            print("\nRunning full network analysis (this may take a moment)...")
            result = run_full_network_analysis(analyzer)
            
            # Print priority recommendations first
            print_priority_recommendations(result["flagged_zones"])
            
            # Then print the full summary
            print(result["summary_text"])
            
            # Ask about CSV export
            export_choice = input("\nWould you like to export flagged zones to CSV? (y/n): ").strip().lower()
            if export_choice == 'y':
                csv_filename = input("Enter filename [default: flagged_zones.csv]: ").strip()
                if not csv_filename:
                    csv_filename = "flagged_zones.csv"
                export_flagged_zones_csv(result["flagged_zones"], csv_filename)
                print(f"[OK] Exported to {csv_filename}")

        elif choice == "5":
            # Start real-time monitoring
            if monitor is not None:
                print("\n[WARN] Real-time monitoring is already running.")
                print("It will continue listening in the background.\n")
            else:
                monitor = RealtimeMonitor(analyzer)
                monitor.start(blocking=False)
                print("\n[OK] Real-time monitoring started.")
                print("Listening for MQTT orientation updates in the background...")
                print("Live updates will be logged. You can continue using other menu options.\n")

        elif choice == "6":
            # Exit - stop monitor if running
            if monitor is not None:
                print("\nStopping real-time monitoring...")
                monitor.stop()
                logger.info("Real-time monitoring stopped")
            logger.info("Exiting analyzer. Thank you!")
            break

        else:
            logger.warning("Invalid option. Please try again.")


def main():
    """
    Main entry point for the Tri-Sector Antenna Coverage Analyzer.

    Parses command-line arguments and runs the analyzer in either
    interactive mode or analysis mode for a specific antenna.
    """
    parser = argparse.ArgumentParser(
        description="Analyze tri-sector antenna coverage and detect interference patterns.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive mode (prompts for tower selection)
  python main.py --data basesites.xlsx

  # Analyze specific antenna
  python main.py --data basesites.xlsx --tower AMIRET_HOJJEJ --cell Amiret_Hojjej_1

  # Run full network analysis with CSV export
  python main.py --data basesites.xlsx --network-analysis --export-csv flagged_zones.csv
        """,
    )

    parser.add_argument(
        "--data",
        type=str,
        required=True,
        help="Path to data file (Excel, CSV, or JSON) containing tower data",
    )
    parser.add_argument(
        "--tower", type=str, help="Tower name for analysis (requires --cell)"
    )
    parser.add_argument("--cell", type=str, help="Cell/antenna name for analysis")
    parser.add_argument(
        "--network-analysis",
        action="store_true",
        help="Run full network analysis (overlap + AI demand estimation) and print a summary report",
    )
    parser.add_argument(
        "--export-csv",
        type=str,
        default=None,
        help="Path to export flagged zones as CSV (use with --network-analysis)",
    )

    args = parser.parse_args()

    try:
        # Load data
        df = load_data(args.data)
        analyzer = CoverageAnalyzer(df)

        # Run full network analysis if --network-analysis flag is set
        if args.network_analysis:
            from report_generator import run_full_network_analysis, print_priority_recommendations
            
            result = run_full_network_analysis(analyzer, csv_output_path=args.export_csv)
            print_priority_recommendations(result["flagged_zones"])
            print(result["summary_text"])
            # Exit after network analysis (don't fall through to interactive mode)
            return

        # Run in specific analysis mode if tower and cell provided
        if args.tower and args.cell:
            tower_info = analyzer.get_tower_info(args.tower)
            if not tower_info:
                logger.error(f"Tower '{args.tower}' not found.")
                sys.exit(1)

            if args.cell not in tower_info["cells"]:
                logger.error(f"Cell '{args.cell}' not found in tower '{args.tower}'.")
                sys.exit(1)

            print(analyzer.generate_report(args.tower, args.cell))

        # Otherwise, run interactive mode
        else:
            interactive_mode(analyzer)

    except FileNotFoundError as e:
        logger.error(f"Error: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
