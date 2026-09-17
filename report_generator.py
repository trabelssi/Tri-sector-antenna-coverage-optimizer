"""
Report Generator Module

Combines coverage overlap analysis and AI-based demand estimation into
human-readable and CSV-exportable network-wide reports.
"""

import csv
import time
from pathlib import Path
from typing import List, Dict
from utils.logger import logger


def generate_network_summary_report(flagged_zones: List[Dict], overlap_summary: Dict[str, int]) -> str:
    """
    Build a human-readable text summary of the whole network, combining
    CoverageAnalyzer.summarize_network_overlap() output and
    demand_estimator.flag_network_zones() output.

    Parameters
    ----------
    flagged_zones : List[Dict]
        Output of demand_estimator.flag_network_zones()
    overlap_summary : Dict[str, int]
        Output of CoverageAnalyzer.summarize_network_overlap()

    Returns
    -------
    str
        Formatted report, following the same header/section style as
        CoverageAnalyzer.generate_report() (80-char '=' header line, etc.)
        for visual consistency with the existing single-antenna report.
    """
    report = []
    
    # Header
    report.append("=" * 80)
    report.append("NETWORK-WIDE COVERAGE AND DEMAND ANALYSIS REPORT")
    report.append("=" * 80)
    
    # Overall overlap statistics
    report.append("--- Overall Network Statistics ---")
    report.append(f"Total antennas analyzed: {overlap_summary.get('total_antennas_analyzed', 0)}")
    report.append(f"Antennas with directly facing overlap: {overlap_summary.get('antennas_with_directly_facing', 0)}")
    report.append(f"Antennas with potential overlap: {overlap_summary.get('antennas_with_potential_overlap', 0)}")
    report.append(f"Antennas with no overlap only: {overlap_summary.get('antennas_with_no_overlap_only', 0)}")
    report.append("")
    
    # Demand distribution
    report.append("--- Demand Level Distribution ---")
    demand_counts = {"low": 0, "medium": 0, "high": 0}
    for zone in flagged_zones:
        demand_level = zone.get("demand_level", "unknown")
        if demand_level in demand_counts:
            demand_counts[demand_level] += 1
    
    report.append(f"Low demand antennas: {demand_counts['low']}")
    report.append(f"Medium demand antennas: {demand_counts['medium']}")
    report.append(f"High demand antennas: {demand_counts['high']}")
    report.append("")
    
    # Recommendation breakdown
    report.append("--- Recommendation Breakdown ---")
    recommendation_counts = {
        "needs_more_coverage": 0,
        "monitor_high_demand_area": 0,
        "candidate_for_coverage_reduction": 0,
        "no_action_needed": 0
    }
    for zone in flagged_zones:
        recommendation = zone.get("recommendation", "unknown")
        if recommendation in recommendation_counts:
            recommendation_counts[recommendation] += 1
    
    report.append(f"Needs more coverage: {recommendation_counts['needs_more_coverage']}")
    report.append(f"Monitor high demand area: {recommendation_counts['monitor_high_demand_area']}")
    report.append(f"Candidate for coverage reduction: {recommendation_counts['candidate_for_coverage_reduction']}")
    report.append(f"No action needed: {recommendation_counts['no_action_needed']}")
    report.append("")
    
    # Footer
    report.append("=" * 80)
    
    return "\n".join(report)


def print_priority_recommendations(flagged_zones: List[Dict], top_n: int = 10) -> None:
    """
    Print (not log — this is direct user-facing CLI output, matching how
    main.py already uses print() for report output) the top_n antennas
    with recommendation == "needs_more_coverage", sorted by session_count
    descending, since these are the highest-priority real-world action
    items. Prints a friendly message if there are none.
    
    Parameters
    ----------
    flagged_zones : List[Dict]
        Output of demand_estimator.flag_network_zones()
    top_n : int, optional
        Number of top priority items to display (default 10)
    """
    # Filter for needs_more_coverage recommendations
    priority_zones = [
        zone for zone in flagged_zones
        if zone.get("recommendation") == "needs_more_coverage"
    ]
    
    if not priority_zones:
        print("\n" + "=" * 80)
        print("PRIORITY RECOMMENDATIONS")
        print("=" * 80)
        print("[OK] No urgent coverage gaps detected. All high-demand areas have adequate overlap.")
        print("=" * 80 + "\n")
        return
    
    # Sort by session_count descending
    priority_zones.sort(key=lambda x: x.get("session_count", 0), reverse=True)
    
    # Take top_n
    display_zones = priority_zones[:top_n]
    
    print("\n" + "=" * 80)
    print("PRIORITY RECOMMENDATIONS - Antennas Needing More Coverage")
    print("=" * 80)
    print(f"Showing top {len(display_zones)} of {len(priority_zones)} high-demand antennas with insufficient overlap:\n")
    
    for i, zone in enumerate(display_zones, 1):
        print(f"{i}. {zone['tower_name']} / {zone['cell_name']}")
        print(f"   Demand: {zone['demand_level']} ({zone['session_count']} sessions)")
        print(f"   Overlapping neighbors: {zone['overlap_count']}")
        print()
    
    print("=" * 80 + "\n")


def export_flagged_zones_csv(flagged_zones: List[Dict], output_path: str) -> None:
    """
    Write flagged_zones to a CSV file for external use (e.g. opening in
    Excel), one row per antenna, columns matching the dict keys returned
    by demand_estimator.flag_network_zones() (tower_name, cell_name,
    demand_level, session_count, overlap_count, recommendation).

    Logs the output path and row count on success.
    
    Parameters
    ----------
    flagged_zones : List[Dict]
        Output of demand_estimator.flag_network_zones()
    output_path : str
        Path where the CSV file should be written
    """
    if not flagged_zones:
        logger.warning("No flagged zones to export")
        return
    
    # Determine fieldnames from the first dict
    fieldnames = list(flagged_zones[0].keys())
    
    with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(flagged_zones)
    
    logger.info(f"Exported {len(flagged_zones)} flagged zones to {output_path}")


def run_full_network_analysis(
    analyzer,  # CoverageAnalyzer instance
    seed: int = 42,
    csv_output_path: str = None,
) -> Dict:
    """
    Run the complete Phase 2 + Phase 4 pipeline in one call:
    1. analyzer.analyze_network()
    2. analyzer.summarize_network_overlap(network_results)
    3. demand_simulator.simulate_session_counts(analyzer.df, seed=seed)
    4. demand_estimator.estimate_demand_levels(demand_df, seed=seed)
    5. demand_estimator.flag_network_zones(network_results, demand_df)

    Then builds and returns the text summary (generate_network_summary_report),
    optionally exports flagged_zones to CSV if csv_output_path is given, and
    logs total elapsed time for the whole pipeline.

    Parameters
    ----------
    analyzer : CoverageAnalyzer
        Initialized CoverageAnalyzer instance with loaded data
    seed : int, optional
        Random seed for reproducibility (default 42)
    csv_output_path : str, optional
        Path to export flagged zones CSV, or None to skip export

    Returns
    -------
    Dict
        {
            "summary_text": str,
            "flagged_zones": List[Dict],
            "overlap_summary": Dict[str, int],
        }
    """
    # Import demand modules locally to keep coverage_analyzer.py independent
    import demand_simulator
    import demand_estimator
    
    start_time = time.time()
    
    # Step 1: Run network-wide overlap analysis
    logger.info("Running network-wide overlap analysis...")
    network_results = analyzer.analyze_network()
    
    # Step 2: Summarize overlap statistics
    overlap_summary = analyzer.summarize_network_overlap(network_results)
    
    # Step 3: Simulate session counts (demand data)
    logger.info("Simulating session counts...")
    demand_df = demand_simulator.simulate_session_counts(analyzer.df, seed=seed)
    
    # Step 4: Estimate demand levels using K-Means clustering
    logger.info("Estimating demand levels with K-Means clustering...")
    demand_df = demand_estimator.estimate_demand_levels(demand_df, seed=seed)
    
    # Step 5: Flag network zones with recommendations
    logger.info("Flagging network zones with recommendations...")
    flagged_zones = demand_estimator.flag_network_zones(network_results, demand_df)
    
    # Build summary report
    summary_text = generate_network_summary_report(flagged_zones, overlap_summary)
    
    # Optional CSV export
    if csv_output_path is not None:
        export_flagged_zones_csv(flagged_zones, csv_output_path)
    
    elapsed_time = time.time() - start_time
    logger.info(f"Full network analysis pipeline completed in {elapsed_time:.2f} seconds")
    
    return {
        "summary_text": summary_text,
        "flagged_zones": flagged_zones,
        "overlap_summary": overlap_summary,
    }
