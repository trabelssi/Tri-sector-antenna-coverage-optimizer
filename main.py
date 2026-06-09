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
import pandas as pd
from pathlib import Path
from coverage_analyzer import CoverageAnalyzer
from utils.logger import logger


def load_data(file_path: str) -> pd.DataFrame:
    """
    Load tower data from an Excel file.

    Parameters
    ----------
    file_path : str
        Path to the Excel file containing tower data

    Returns
    -------
    pd.DataFrame
        DataFrame with tower and antenna data

    Raises
    ------
    FileNotFoundError
        If the file does not exist
    Exception
        If the file cannot be read
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"Excel file not found: {file_path}")

    try:
        df = pd.read_excel(file_path)
        logger.info(f"Successfully loaded data from: {file_path}")
        logger.info(f"Total rows: {len(df)}, Total towers: {df['Site_Name'].nunique()}")
        return df
    except Exception as e:
        raise Exception(f"Error reading Excel file: {e}")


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
    print("\n" + "=" * 70)
    print("TRI-SECTOR ANTENNA COVERAGE ANALYZER - INTERACTIVE MODE")
    print("=" * 70)

    while True:
        print("\nOptions:")
        print("  1. Analyze antenna coverage")
        print("  2. View tower information")
        print("  3. List all available towers")
        print("  4. Exit")

        choice = input("\nSelect option (1-4): ").strip()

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
        """,
    )

    parser.add_argument(
        "--data",
        type=str,
        required=True,
        help="Path to Excel file containing tower data",
    )
    parser.add_argument(
        "--tower", type=str, help="Tower name for analysis (requires --cell)"
    )
    parser.add_argument("--cell", type=str, help="Cell/antenna name for analysis")

    args = parser.parse_args()

    try:
        # Load data
        df = load_data(args.data)
        analyzer = CoverageAnalyzer(df)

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
