#!/usr/bin/env python3
import sys
import logging
from robot import WallERobot

# Set up logging to console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

def main():
    logging.info("Starting Wall-E Robot Application...")
    
    # Initialize the robot
    # Pins and thresholds can be configured inside WallERobot constructor
    robot = WallERobot()
    
    try:
        # Start the robot state machine and loops
        robot.start()
    except KeyboardInterrupt:
        logging.info("Application interrupted via Keyboard (Ctrl+C). Cleaning up...")
    except Exception as e:
        logging.critical(f"Unhandled exception occurred in main application loop: {e}", exc_info=True)
    finally:
        # Always trigger shutdown to stop motors and close GPIO connections
        robot.stop()
        logging.info("Wall-E Robot Application stopped.")

if __name__ == "__main__":
    main()
