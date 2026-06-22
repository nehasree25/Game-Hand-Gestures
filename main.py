"""Main Entry Point for the Finger Tracking Game.

Simple script to instantiate the Game controller and run the loop.
"""

import sys
from game import Game

def main():
    """Starts the game loop."""
    try:
        game = Game()
        game.run()
    except Exception as e:
        print(f"Error executing game: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
