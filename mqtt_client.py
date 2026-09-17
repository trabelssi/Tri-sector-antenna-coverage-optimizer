"""
MQTT Client Module

Connects to a local MQTT broker to receive real-time antenna orientation
updates. In this phase, incoming messages are validated and logged only;
wiring updates into live coverage re-analysis happens in a later phase.
"""

import json
import paho.mqtt.client as mqtt
from utils.logger import logger

# --- Configuration (local broker defaults) ---
MQTT_BROKER_HOST = "localhost"
MQTT_BROKER_PORT = 1883
MQTT_TOPIC = "towers/+/antennas/+/orientation"
MQTT_KEEPALIVE = 60


def build_client(on_message_callback=None, broker_host=None, broker_port=None) -> mqtt.Client:
    """
    Build and configure an MQTT client for local broker use.

    Parameters
    ----------
    on_message_callback : callable, optional
        Function called with (tower_name, cell_name, new_azimuth) whenever
        a valid orientation update message is received. If not provided,
        received messages are only logged.
    broker_host : str, optional
        MQTT broker hostname (default: MQTT_BROKER_HOST)
    broker_port : int, optional
        MQTT broker port (default: MQTT_BROKER_PORT)

    Returns
    -------
    mqtt.Client
        Configured (but not yet connected) MQTT client instance.
    """
    # Use module defaults if not provided
    host = broker_host if broker_host is not None else MQTT_BROKER_HOST
    port = broker_port if broker_port is not None else MQTT_BROKER_PORT
    
    # Create client instance
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    
    # Store config for use in callbacks
    client._broker_host = host
    client._broker_port = port
    client._custom_callback = on_message_callback
    
    def on_connect(client, userdata, flags, reason_code, properties):
        """Callback when client connects to broker."""
        logger.info(f"Connected to MQTT broker at {client._broker_host}:{client._broker_port} (rc={reason_code})")
        # Subscribe to the orientation update topic
        client.subscribe(MQTT_TOPIC)
        logger.info(f"Subscribed to topic: {MQTT_TOPIC}")
    
    def on_message(client, userdata, msg):
        """Callback when a message is received."""
        try:
            # Parse and validate the message
            parsed = parse_orientation_message(msg.topic, msg.payload)
            tower_name = parsed["tower_name"]
            cell_name = parsed["cell_name"]
            azimuth = parsed["azimuth"]
            
            # Log the received update
            logger.info(f"Orientation update received: {tower_name}/{cell_name} -> azimuth={azimuth}")
            
            # Call custom callback if provided
            if client._custom_callback is not None:
                client._custom_callback(tower_name, cell_name, azimuth)
                
        except ValueError as e:
            # Log malformed messages but don't crash
            logger.warning(f"Ignored malformed MQTT message on topic {msg.topic}: {e}")
    
    def on_disconnect(client, userdata, flags, reason_code, properties):
        """Callback when client disconnects from broker."""
        logger.warning(f"Disconnected from MQTT broker at {client._broker_host}:{client._broker_port} (rc={reason_code})")
    
    # Attach callbacks
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect
    
    return client


def parse_orientation_message(topic: str, payload: bytes) -> dict:
    """
    Parse and validate an incoming MQTT message.

    Expected topic shape: "towers/{tower_name}/antennas/{cell_name}/orientation"
    Expected JSON payload shape: {"azimuth": <float 0-360>}

    Parameters
    ----------
    topic : str
        MQTT topic string
    payload : bytes
        MQTT message payload

    Returns
    -------
    dict
        {"tower_name": str, "cell_name": str, "azimuth": float}

    Raises
    ------
    ValueError
        If the topic doesn't match the expected pattern, the payload isn't
        valid JSON, the azimuth field is missing, or azimuth is out of the
        0-360 range.
    """
    # Parse topic structure
    segments = topic.split("/")
    
    # Validate topic has exactly 5 segments
    if len(segments) != 5:
        raise ValueError(
            f"Topic must have 5 segments (towers/name/antennas/name/orientation), got {len(segments)}"
        )
    
    # Validate topic pattern
    if segments[0] != "towers":
        raise ValueError(f"Topic must start with 'towers', got '{segments[0]}'")
    if segments[2] != "antennas":
        raise ValueError(f"Topic segment 3 must be 'antennas', got '{segments[2]}'")
    if segments[4] != "orientation":
        raise ValueError(f"Topic must end with 'orientation', got '{segments[4]}'")
    
    # Extract tower and cell names
    tower_name = segments[1]
    cell_name = segments[3]
    
    # Parse JSON payload
    try:
        data = json.loads(payload.decode())
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise ValueError(f"Invalid JSON payload: {e}")
    
    # Validate azimuth field exists
    if "azimuth" not in data:
        raise ValueError("Missing required field 'azimuth' in payload")
    
    azimuth = data["azimuth"]
    
    # Validate azimuth is numeric
    try:
        azimuth = float(azimuth)
    except (TypeError, ValueError):
        raise ValueError(f"Azimuth must be numeric, got: {azimuth}")
    
    # Validate azimuth range (0-360 degrees)
    if not (0 <= azimuth <= 360):
        raise ValueError(f"Invalid azimuth: {azimuth}. Azimuth must be between 0 and 360 degrees.")
    
    return {
        "tower_name": tower_name,
        "cell_name": cell_name,
        "azimuth": azimuth
    }


def run_client_forever():
    """
    Convenience entry point: build a client that logs every received
    orientation update, connect to the local broker, and block on
    loop_forever(). Intended for manual/interactive testing of this phase
    only (e.g. `python mqtt_client.py`), not used by main.py yet.
    """
    logger.info("Starting MQTT client for orientation updates...")
    logger.info(f"Connecting to broker at {MQTT_BROKER_HOST}:{MQTT_BROKER_PORT}")
    logger.info(f"Subscribing to topic pattern: {MQTT_TOPIC}")
    
    # Build client without custom callback (just logging)
    client = build_client()
    
    # Connect to broker
    client.connect(MQTT_BROKER_HOST, MQTT_BROKER_PORT, MQTT_KEEPALIVE)
    
    # Start the loop and block forever
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down MQTT client...")
        client.disconnect()


if __name__ == "__main__":
    run_client_forever()
