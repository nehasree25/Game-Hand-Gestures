"""Core Game State Engine and Dynamic Game Loop.

Integrates players, obstacles, coins, sounds, trackers, and UI systems
under a standard state machine. Includes difficulty adjustments and auto-pauses.
"""

import os
import json
import time
from typing import List
import pygame
import numpy as np

from config import (
    WINDOW_WIDTH, WINDOW_HEIGHT, TARGET_FPS, HIGH_SCORE_FILE,
    INITIAL_LIVES, INITIAL_OBSTACLE_SPEED, SPEED_INCREMENT,
    INITIAL_SPAWN_INTERVAL, SPAWN_INTERVAL_DECREMENT, MIN_SPAWN_INTERVAL,
    COIN_SPAWN_INTERVAL, LOST_TIMEOUT_SECONDS, BG_COLOR, GRID_COLOR,
    COLOR_CYAN, COLOR_PINK, COLOR_GOLD, COLOR_GREEN
)
from sound import SoundSynthesizer
from hand_tracker import HandTracker
from player import Player
from obstacle import Obstacle
from coin import Coin
from effects import EffectManager
from ui import GameUI, UIButton, get_font, draw_glass_panel


class Game:
    """The central state machine and coordinator of the game execution."""
    
    # State constants
    STATE_MENU = 0
    STATE_INSTRUCTIONS = 1
    STATE_PLAYING = 2
    STATE_PAUSED = 3
    STATE_GAME_OVER = 4

    def __init__(self):
        # Initialize pygame engine
        pygame.init()
        pygame.font.init()
        
        # Screen surface
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Neon Tracer: Ultra-Smooth Finger Tracking")
        
        self.clock = pygame.time.Clock()
        self.running = True
        self.state = self.STATE_MENU
        
        # Control mode: "WEBCAM" or "MOUSE"
        self.control_mode = "WEBCAM"
        
        # Initialize subsystems
        self.sounds = SoundSynthesizer()
        self.ui = GameUI()
        self.effects = EffectManager()
        
        # Initialize tracker
        self.tracker = HandTracker()
        # If webcam is unavailable at start, default to mouse mode
        if not self.tracker.camera.is_opened():
            print("Webcam not detected. Defaulting to Mouse Control Mode.")
            self.control_mode = "MOUSE"

        # Game state entities
        self.player = Player(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
        self.obstacles: List[Obstacle] = []
        self.coins: List[Coin] = []
        
        # Statistics
        self.score = 0
        self.combo_multiplier = 1
        self.lives = INITIAL_LIVES
        self.high_score = self._load_high_score()
        self.fps = 0.0
        
        # Spawning and background speed clocks (in milliseconds)
        self.obstacle_timer = 0.0
        self.coin_timer = 0.0
        self.bg_scroll_y = 0.0
        
        # Dynamic difficulty variables
        self.current_obstacle_speed = INITIAL_OBSTACLE_SPEED
        self.current_spawn_interval = INITIAL_SPAWN_INTERVAL
        
        # Lost tracking timer
        self.lost_tracking_timer = 0.0
        self.is_tracking_active = False
        
        # Build UI buttons
        self._setup_buttons()

    def _setup_buttons(self):
        """Constructs click-interaction buttons for screens."""
        btn_font = get_font("Segoe UI", 20, bold=True)
        cx = WINDOW_WIDTH // 2
        cy = WINDOW_HEIGHT // 2
        
        # Main Menu buttons
        self.menu_buttons = [
            UIButton(cx, cy - 20, 240, 48, "START GAME", btn_font, callback=self.start_game),
            UIButton(cx, cy + 45, 240, 48, "INSTRUCTIONS", btn_font, callback=self.show_instructions),
            UIButton(cx, cy + 110, 240, 48, "EXIT ENGINE", btn_font, callback=self.exit_game)
        ]
        
        # Instructions back button
        self.instr_back_btn = UIButton(cx, cy + 200, 200, 45, "BACK TO MENU", btn_font, callback=self.show_menu)
        
        # Game Over buttons
        self.game_over_buttons = [
            UIButton(cx, cy + 65, 240, 45, "RESTART GAME", btn_font, callback=self.start_game),
            UIButton(cx, cy + 125, 240, 45, "MAIN MENU", btn_font, callback=self.show_menu)
        ]

    def _load_high_score(self) -> int:
        """Loads persisting high score from local json file."""
        if os.path.exists(HIGH_SCORE_FILE):
            try:
                with open(HIGH_SCORE_FILE, "r") as f:
                    data = json.load(f)
                    return data.get("highscore", 0)
            except Exception as e:
                print(f"Error loading high score: {e}")
        return 0

    def _save_high_score(self):
        """Writes current high score to local json file."""
        try:
            with open(HIGH_SCORE_FILE, "w") as f:
                json.dump({"highscore": self.high_score}, f)
        except Exception as e:
            print(f"Error saving high score: {e}")

    def start_game(self):
        """Initializes gameplay settings and variables for play start."""
        self.player = Player(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
        self.obstacles.clear()
        self.coins.clear()
        self.effects.particles.clear()
        self.effects.floating_texts.clear()
        
        self.score = 0
        self.combo_multiplier = 1
        self.lives = INITIAL_LIVES
        
        self.obstacle_timer = 0.0
        self.coin_timer = 0.0
        self.lost_tracking_timer = 0.0
        
        # Reset difficulties
        self.current_obstacle_speed = INITIAL_OBSTACLE_SPEED
        self.current_spawn_interval = INITIAL_SPAWN_INTERVAL
        
        self.tracker.reset_smoothing()
        self.state = self.STATE_PLAYING
        
        if self.sounds.enabled:
            self.sounds.play_level_up()

    def show_instructions(self):
        """Displays instructions panel."""
        self.state = self.STATE_INSTRUCTIONS

    def show_menu(self):
        """Displays menu panel."""
        self.state = self.STATE_MENU

    def exit_game(self):
        """Closes program loops and exits."""
        self.running = False

    def toggle_pause(self):
        """Toggles pauses, updating audio triggers."""
        if self.state == self.STATE_PLAYING:
            self.state = self.STATE_PAUSED
            self.sounds.play_pause()
        elif self.state == self.STATE_PAUSED:
            self.state = self.STATE_PLAYING
            self.sounds.play_pause()
            self.tracker.reset_smoothing()
            self.lost_tracking_timer = 0.0

    def handle_events(self):
        """Monitors keyboard and mouse input events."""
        mouse_pos = pygame.mouse.get_pos()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1: # Left click
                    # Process button clicks based on states
                    if self.state == self.STATE_MENU:
                        for btn in self.menu_buttons:
                            btn.check_click(mouse_pos)
                    elif self.state == self.STATE_INSTRUCTIONS:
                        self.instr_back_btn.check_click(mouse_pos)
                    elif self.state == self.STATE_GAME_OVER:
                        for btn in self.game_over_buttons:
                            btn.check_click(mouse_pos)
                    elif self.state == self.STATE_PAUSED:
                        # Clicking anywhere resumes in mouse fallback mode
                        if self.control_mode == "MOUSE":
                            self.toggle_pause()

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == self.STATE_PLAYING:
                        self.toggle_pause()
                    elif self.state == self.STATE_PAUSED:
                        self.toggle_pause()
                    elif self.state in [self.STATE_INSTRUCTIONS, self.STATE_GAME_OVER]:
                        self.show_menu()
                        
                elif event.key in [pygame.K_SPACE, pygame.K_p]:
                    if self.state in [self.STATE_PLAYING, self.STATE_PAUSED]:
                        self.toggle_pause()
                        
                elif event.key == pygame.K_m:
                    # Toggle controller modes in menu screens
                    if self.state == self.STATE_MENU:
                        if self.tracker.camera.is_opened():
                            self.control_mode = "MOUSE" if self.control_mode == "WEBCAM" else "WEBCAM"
                            self.sounds.play_pause()
                            print(f"Control mode toggled: {self.control_mode}")
                        else:
                            self.effects.add_floating_text(
                                WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 160, 
                                "Webcam unavailable - Mouse locked", COLOR_PINK, 
                                self.ui.font_hud
                            )

    def _update_difficulty(self):
        """Scales obstacle speeds and spawning parameters adaptively."""
        # Calculate ideal difficulty tier based on score
        # e.g., Tier level scales every 1500 points
        difficulty_level = int(self.score / 1500)
        
        # Scale parameters
        self.current_obstacle_speed = INITIAL_OBSTACLE_SPEED + (difficulty_level * SPEED_INCREMENT)
        self.current_spawn_interval = max(
            MIN_SPAWN_INTERVAL, 
            INITIAL_SPAWN_INTERVAL - (difficulty_level * SPAWN_INTERVAL_DECREMENT)
        )

    def _update_playing(self, dt: float, target_pos: tuple):
        """Drives gameplay updates: movements, collisions, timers, and difficulty."""
        # Scroll background grid proportional to obstacle speed
        self.bg_scroll_y += self.current_obstacle_speed * dt * 35.0
        
        # Update player coordinate tracking
        px, py = target_pos
        self.player.set_target(px, py)
        self.player.update(dt)
        
        # Handle dynamic obstacle spawning
        self.obstacle_timer += dt * 1000.0  # Convert to ms
        if self.obstacle_timer >= self.current_spawn_interval:
            self.obstacles.append(Obstacle(self.current_obstacle_speed))
            self.obstacle_timer = 0.0
            
        # Handle dynamic coin spawning
        self.coin_timer += dt * 1000.0
        if self.coin_timer >= COIN_SPAWN_INTERVAL:
            self.coins.append(Coin())
            self.coin_timer = 0.0
            
        # Update entities (obstacles)
        for obs in self.obstacles:
            obs.update(dt)
            # Collision checks
            if obs.collides_with(self.player.x, self.player.y, self.player.collision_radius):
                if not self.player.invulnerable:
                    # Deduct life
                    self.lives -= 1
                    self.player.trigger_invulnerability()
                    self.effects.trigger_player_hit(self.player.x, self.player.y)
                    self.effects.add_floating_text(
                        self.player.x, self.player.y - 40, "DANGER! LIVES -1", COLOR_PINK, self.ui.font_medium
                    )
                    self.sounds.play_hit()
                    self.combo_multiplier = 1 # Reset combo
                    
                    # Check game over conditions
                    if self.lives <= 0:
                        self.state = self.STATE_GAME_OVER
                        self.sounds.play_game_over()
                        # Update highscore
                        if self.score > self.high_score:
                            self.high_score = self.score
                            self._save_high_score()
                        break
                        
            # Particle effect when obstacles fall off-screen or drift
            # Clean up off-screen
        self.obstacles = [obs for obs in self.obstacles if not obs.is_off_screen()]
        
        # Update entities (coins)
        for coin in self.coins:
            coin.update(dt, self.player.x, self.player.y)
            # Pickup check
            if coin.collides_with(self.player.x, self.player.y, self.player.collision_radius):
                # Score values scaled by combo multipliers
                add_score = 100 * self.combo_multiplier
                self.score += add_score
                
                # Floating alerts
                combo_lbl = f"+{add_score}" if self.combo_multiplier == 1 else f"+{add_score} (x{self.combo_multiplier})"
                self.effects.add_floating_text(
                    coin.x, coin.y - 20, combo_lbl, COLOR_GOLD, self.ui.font_medium
                )
                self.effects.trigger_coin_pickup(coin.x, coin.y)
                self.sounds.play_coin()
                
                # Add to combo levels (every 3 consecutive coins increment combo multiplier)
                # Cap combo at x10 to balance scoring
                if self.combo_multiplier < 10 and self.score > 0:
                    # Let's say combo increases every 3 coins
                    # We can use simple counter or check score steps. 
                    # Let's make it simpler: every coin adds 1 to combo count, 
                    # and multiplier advances every 4 coins
                    self.combo_multiplier = min(10, self.combo_multiplier + 1)
                
                coin.y = WINDOW_HEIGHT + 100 # Flag for deletion
                
        self.coins = [c for c in self.coins if not c.is_off_screen()]
        
        # Run difficulty scaling
        self._update_difficulty()

    def update(self, dt: float):
        """Orchestrates system coordinate/frame ticks."""
        # Grab tracker information asynchronously
        self.is_tracking_active, tracked_coords, preview_frame = self.tracker.update()
        
        # Update button hover scaling on menu pages
        mouse_pos = pygame.mouse.get_pos()
        if self.state == self.STATE_MENU:
            for btn in self.menu_buttons:
                btn.update(mouse_pos, self.sounds)
        elif self.state == self.STATE_INSTRUCTIONS:
            self.instr_back_btn.update(mouse_pos, self.sounds)
        elif self.state == self.STATE_GAME_OVER:
            for btn in self.game_over_buttons:
                btn.update(mouse_pos, self.sounds)

        # Floating pulse updater for UI animations
        self.ui.update(dt)
        
        # Core game playing updates
        if self.state == self.STATE_PLAYING:
            target_pos = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
            
            # Determine controller targeting coordinates
            if self.control_mode == "WEBCAM":
                if self.is_tracking_active and tracked_coords is not None:
                    target_pos = tracked_coords
                    self.lost_tracking_timer = 0.0
                else:
                    # Tracking lost: increment timer before auto-pause
                    self.lost_tracking_timer += dt
                    if self.lost_tracking_timer >= LOST_TIMEOUT_SECONDS:
                        self.toggle_pause()
                    # Keep player cruising forward in current vector
                    target_pos = (self.player.x, self.player.y)
            else:
                # Mouse fallback control
                target_pos = mouse_pos

            # Update gameplay ticks
            self._update_playing(dt, target_pos)
            
        elif self.state == self.STATE_PAUSED:
            # Auto-resume when hand is re-detected
            if self.control_mode == "WEBCAM" and self.is_tracking_active:
                self.toggle_pause()

        # Update global visual effects (particles, camera shakes)
        self.effects.update(dt)

    def draw(self):
        """Renders frames to display."""
        # Render onto a base scene surface (enables easy fullscreen filters or shakes)
        base_surf = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        base_surf.fill(BG_COLOR)
        
        # Draw background grids
        self.ui.draw_bg_grid(base_surf, self.bg_scroll_y)
        
        # Draw game objects
        if self.state in [self.STATE_PLAYING, self.STATE_PAUSED, self.STATE_GAME_OVER]:
            # Coins
            for coin in self.coins:
                coin.draw(base_surf)
            # Obstacles
            for obs in self.obstacles:
                obs.draw(base_surf)
            # Player
            self.player.draw(base_surf)
            # Particles and floating labels
            self.effects.draw(base_surf)

        # Draw state overlays
        if self.state == self.STATE_MENU:
            self.ui.draw_menu(base_surf, self.menu_buttons)
            
        elif self.state == self.STATE_INSTRUCTIONS:
            self.ui.draw_instructions(base_surf, self.instr_back_btn)
            
        elif self.state == self.STATE_GAME_OVER:
            self.ui.draw_game_over(base_surf, self.score, self.high_score, self.game_over_buttons)

        # Draw HUD overlay
        if self.state in [self.STATE_PLAYING, self.STATE_PAUSED]:
            # Prepare camera frame preview
            preview_frame = None
            if self.tracker.camera.is_opened():
                _, _, preview_frame = self.tracker.update()
                
            self.ui.draw_hud(
                base_surf,
                self.score,
                self.high_score,
                self.combo_multiplier,
                self.lives,
                self.fps,
                self.tracker.tracking_status,
                preview_frame,
                self.tracker.fps,
                self.control_mode
            )
            
        if self.state == self.STATE_PAUSED:
            self.ui.draw_pause_overlay(base_surf, self.control_mode)

        # Apply screen shake displacement onto final draw screen
        shake_ox = int(self.effects.shake.offset_x)
        shake_oy = int(self.effects.shake.offset_y)
        
        # Blit final frame with camera offsets
        self.screen.blit(base_surf, (shake_ox, shake_oy))
        
        pygame.display.flip()

    def run(self):
        """Starts the main run loop."""
        last_time = time.time()
        
        while self.running:
            # Handle user interaction events
            self.handle_events()
            
            # Tick time differences
            current_time = time.time()
            dt = current_time - last_time
            last_time = current_time
            
            # Avoid giant steps on computer freeze
            dt = min(0.1, dt)
            
            # Update FPS tracking metrics
            self.fps = self.clock.get_fps()
            
            # Update coordinates
            self.update(dt)
            
            # Render frame
            self.draw()
            
            # Standard loop tick rate (60 FPS)
            self.clock.tick(TARGET_FPS)

        # Clean exit release routines
        self.tracker.release()
        pygame.quit()
