"""
Realtime Monitor Module

Wires the MQTT client to a CoverageAnalyzer instance: when an antenna
orientation update arrives, updates the analyzer's data and re-runs
interference analysis for that antenna, logging the result.
"""

import threading
from coverage_analyzer import CoverageAnalyzer
from mqtt_client import build_client, MQTT_BROKER_HOST, MQTT_BROKER_PORT
from utils.logger import logger


class RealtimeMonitor:
    """
    Connects an MQTT client to a CoverageAnalyzer so orientation updates
    trigger automatic re-analysis.

    Attributes
    ----------
    analyzer : CoverageAnalyzer
        The analyzer instance whose data gets updated live.
    client : mqtt.Client
        The underlying MQTT client (from mqtt_client.build_client).
    lock : threading.Lock
        Guards access to `analyzer` so concurrent MQTT messages don't
        race on self.df or self.analysis_results.
    """

    def __init__(self, analyzer: CoverageAnalyzer, max_recent_updates: int = 50):
        """
        Initialize the RealtimeMonitor with a CoverageAnalyzer instance.

        Parameters
        ----------
        analyzer : CoverageAnalyzer
            The analyzer instance to update and re-analyze when MQTT
            orientation updates arrive.
        max_recent_updates : int, optional
            Maximum number of recent updates to keep in memory (default 50)
        """
        self.analyzer = analyzer
        self.lock = threading.Lock()
        self.client = build_client(on_message_callback=self._handle_update)
        self._is_started = False
        self.recent_updates = []  # List of recent update dicts
        self.max_recent_updates = max_recent_updates

    def _handle_update(self, tower_name: str, cell_name: str, azimuth: float) -> None:
        """
        Callback passed to mqtt_client.build_client(). Runs on the MQTT
        client's network thread — must acquire self.lock before touching
        self.analyzer, since CoverageAnalyzer is not thread-safe on its own.

        This method never raises — all exceptions are caught and logged.

        Parameters
        ----------
        tower_name : str
            Name of the tower (Site_Name)
        cell_name : str
            Name of the cell/antenna (Cell_name)
        azimuth : float
            New azimuth value (0-360 degrees)
        """
        try:
            with self.lock:
                # Update the analyzer's DataFrame
                updated = self.analyzer.update_azimuth(tower_name, cell_name, azimuth)
                
                # If the update succeeded, re-analyze that antenna
                if updated:
                    results = self.analyzer.analyze(tower_name, cell_name)
                    
                    # Record this update in recent_updates list
                    import datetime
                    update_record = {
                        "timestamp": datetime.datetime.now(),
                        "tower_name": tower_name,
                        "cell_name": cell_name,
                        "new_azimuth": azimuth,
                        "directly_facing": len(results['directly_facing']),
                        "potential_overlap": len(results['potential_overlap']),
                        "no_overlap": len(results['no_overlap'])
                    }
                    
                    # Add to recent updates, keeping only the last N
                    self.recent_updates.append(update_record)
                    if len(self.recent_updates) > self.max_recent_updates:
                        self.recent_updates.pop(0)  # Remove oldest
                    
                    # Log a concise summary of the re-analysis
                    logger.info(
                        f"Re-analyzed {tower_name}/{cell_name} after live update: "
                        f"{len(results['directly_facing'])} directly facing, "
                        f"{len(results['potential_overlap'])} potential overlap, "
                        f"{len(results['no_overlap'])} no overlap"
                    )
        except Exception as e:
            # Never let an exception escape and kill the MQTT thread
            logger.error(f"Error handling live update for {tower_name}/{cell_name}: {e}")

    def get_recent_updates(self) -> list:
        """
        Get a copy of recent updates list (thread-safe).
        
        Returns
        -------
        list
            List of update dicts, each containing:
            - timestamp: datetime of update
            - tower_name: str
            - cell_name: str
            - new_azimuth: float
            - directly_facing: int (count)
            - potential_overlap: int (count)
            - no_overlap: int (count)
        """
        with self.lock:
            return list(self.recent_updates)  # Return a copy

    def start(self, blocking: bool = False) -> None:
        """
        Connect to the broker and start listening for updates.

        Parameters
        ----------
        blocking : bool
            If True, blocks the calling thread forever (loop_forever()).
            If False (default), runs the MQTT network loop in a background
            thread (loop_start()) and returns immediately, so the caller
            (e.g. main.py's interactive mode) can keep running.
        """
        if self._is_started:
            logger.warning("RealtimeMonitor already started, ignoring start() call")
            return
        
        logger.info(f"Starting RealtimeMonitor, connecting to {MQTT_BROKER_HOST}:{MQTT_BROKER_PORT}")
        
        # Connect to the broker
        self.client.connect(MQTT_BROKER_HOST, MQTT_BROKER_PORT, keepalive=60)
        
        if blocking:
            # Block on this thread forever (useful for dedicated monitoring scripts)
            logger.info("Running MQTT client in blocking mode (loop_forever)")
            self._is_started = True
            self.client.loop_forever()
        else:
            # Run in background thread and return immediately
            logger.info("Running MQTT client in background mode (loop_start)")
            self.client.loop_start()
            self._is_started = True

    def stop(self) -> None:
        """Disconnect the client and stop the background loop if running."""
        if not self._is_started:
            logger.warning("RealtimeMonitor not started, ignoring stop() call")
            return
        
        logger.info("Stopping RealtimeMonitor...")
        
        # Stop the background loop (no-op if loop_forever was used)
        self.client.loop_stop()
        
        # Disconnect from broker
        self.client.disconnect()
        
        self._is_started = False
        logger.info("RealtimeMonitor stopped")
