"""Global configuration settings for the Ultra-Smooth Finger Tracking Game."""

import os

# Screen dimensions
WINDOW_WIDTH = 1024
WINDOW_HEIGHT = 768
TARGET_FPS = 60

# Cyberpunk Modern Neon Palette (RGB)
BG_COLOR = (8, 7, 16)         # Ultra-dark deep space background
GRID_COLOR = (24, 20, 48)      # Soft grid lines for depth
COLOR_CYAN = (0, 243, 255)     # Glowing electric cyan (Player, positive UI elements)
COLOR_PINK = (255, 0, 127)     # Neon magenta/pink (Obstacles, warnings)
COLOR_GOLD = (255, 215, 0)     # Neon gold (Coins, combos, rewards)
COLOR_GREEN = (57, 255, 20)    # Active tracking / healthy green
COLOR_RED = (255, 30, 30)      # Dead / damaged red
COLOR_WHITE = (240, 240, 250)   # High-contrast text white
COLOR_MUTED = (130, 130, 150)   # Secondary text / details
COLOR_PANEL_BG = (20, 18, 38, 160) # Semi-transparent dark background (RGBA) for panels
COLOR_BORDER = (50, 45, 80, 200)   # Panel borders (RGBA)

# Hand tracking parameters
CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
FLIP_HORIZONTAL = True          # Mirror webcam so left-right moves match player intuition

# Confidence settings for MediaPipe
MIN_DETECTION_CONFIDENCE = 0.7
MIN_TRACKING_CONFIDENCE = 0.7

# Coordinate smoothing parameters
EMA_ALPHA = 0.18               # Exponential Moving Average factor (0 to 1). Lower = smoother, Higher = faster.
DEAD_ZONE_PX = 4                # Pixel distance threshold below which movement is ignored (prevents micro-jitters)
INTERPOLATION_SPEED = 0.15     # Lerp speed for player movement towards tracked coordinate (0 to 1)

# Gameplay settings
INITIAL_LIVES = 3
INITIAL_OBSTACLE_SPEED = 4.0
SPEED_INCREMENT = 0.3
SPAWN_INTERVAL_DECREMENT = 50   # Decrease spawn interval on difficulty level up
MIN_SPAWN_INTERVAL = 350        # Minimum interval for obstacle spawning (ms)
INITIAL_SPAWN_INTERVAL = 1100   # Initial spawn interval for obstacles (ms)
COIN_SPAWN_INTERVAL = 1300      # Spawn interval for coins (ms)
MAGNET_DISTANCE_PX = 150       # Distance at which coins are sucked towards the player
MAGNET_FORCE = 0.15            # Attraction interpolation speed for magnetic coins

# System thresholds
LOST_TIMEOUT_SECONDS = 1.5      # Secondary timer before auto-pausing when hand disappears

# Asset settings
HIGH_SCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.json")
FONT_NAME = "Segoe UI"          # Fallback system font
FONT_TITLE = "Century Gothic"   # System font with a modern geometric look
