"""Player Object Logic, Controls, and Visual Trails.

Handles interpolation of player coordinates, movement boundaries, 
invulnerability shield indicators, and a fading motion trail.
"""

from collections import deque
from typing import Tuple, List
import pygame
import numpy as np
from config import (
    WINDOW_WIDTH, WINDOW_HEIGHT, COLOR_CYAN, COLOR_WHITE, 
    INTERPOLATION_SPEED, TARGET_FPS
)

class Player:
    """The game character controlled by the user's hand."""
    def __init__(self, start_x: float, start_y: float):
        self.x = start_x
        self.y = start_y
        self.target_x = start_x
        self.target_y = start_y
        
        # Dimensions
        self.radius = 22
        self.collision_radius = 16
        
        # Motion trail history
        self.trail_history = deque(maxlen=12)
        
        # Invulnerability states (damage cooldowns)
        self.invulnerable = False
        self.invulnerability_duration = 1.5  # Seconds
        self.invulnerable_timer = 0.0
        
        # Shield rotation angle for aesthetics
        self.shield_angle = 0.0
        
    def set_target(self, tx: float, ty: float):
        """Set the target coordinate the player should slide towards."""
        # Clamp targets within screen boundaries
        self.target_x = max(self.radius, min(WINDOW_WIDTH - self.radius, tx))
        self.target_y = max(self.radius, min(WINDOW_HEIGHT - self.radius, ty))

    def trigger_invulnerability(self):
        """Activates shield / invulnerability frame."""
        self.invulnerable = True
        self.invulnerable_timer = self.invulnerability_duration

    def update(self, dt: float):
        """Updates player positions using frame-rate independent interpolation."""
        # Update invulnerability timer
        if self.invulnerable:
            self.invulnerable_timer -= dt
            if self.invulnerable_timer <= 0:
                self.invulnerable = False
                
            # Rotate shield outline
            self.shield_angle += 120.0 * dt  # 120 degrees per second
            if self.shield_angle >= 360.0:
                self.shield_angle -= 360.0

        # Frame-rate independent LERP calculation:
        # LERP_FACTOR = 1 - (1 - SPEED) ^ (dt * TARGET_FPS)
        factor = 1.0 - (1.0 - INTERPOLATION_SPEED) ** (dt * TARGET_FPS)
        
        # Clamp factor in case dt is unusually high (e.g. window drag lag)
        factor = max(0.0, min(1.0, factor))
        
        # Update coordinates
        self.x += (self.target_x - self.x) * factor
        self.y += (self.target_y - self.y) * factor
        
        # Push current position to trail deque
        self.trail_history.append((self.x, self.y))

    def draw(self, screen: pygame.Surface):
        """Draws the player ship, glowing trail, and shield visualizer."""
        # Draw motion trail (transparent circles)
        num_trail = len(self.trail_history)
        for idx, pos in enumerate(self.trail_history):
            # Scale alpha and radius based on index position (older points are smaller/fader)
            progress = (idx + 1) / num_trail
            alpha = int(140 * progress)
            trail_radius = int(self.radius * 0.7 * progress)
            if trail_radius < 1:
                trail_radius = 1
                
            # Render transparent circle on helper surface
            trail_surf = pygame.Surface((trail_radius * 2, trail_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(
                trail_surf, 
                (COLOR_CYAN[0], COLOR_CYAN[1], COLOR_CYAN[2], alpha), 
                (trail_radius, trail_radius), 
                trail_radius
            )
            screen.blit(trail_surf, (int(pos[0]) - trail_radius, int(pos[1]) - trail_radius))

        # Draw Player Ship: A futuristic neon delta wing (triangle)
        px, py = int(self.x), int(self.y)
        
        # Vector points for a sleek ship pointing upwards
        points = [
            (px, py - self.radius),                   # Nose
            (px - self.radius * 0.8, py + self.radius * 0.7), # Bottom left
            (px, py + self.radius * 0.2),                   # Bottom center recess
            (px + self.radius * 0.8, py + self.radius * 0.7), # Bottom right
        ]
        
        # If invulnerable, flicker the ship to indicate shield status
        if self.invulnerable and int(self.invulnerable_timer * 15) % 2 == 0:
            # Skip drawing ship body for a flicker frame
            pass
        else:
            # Draw glowing ship base outlines
            pygame.draw.polygon(screen, COLOR_CYAN, points, 3)
            # Draw inner solid cockpit
            inner_points = [
                (px, py - self.radius * 0.4),
                (px - self.radius * 0.3, py + self.radius * 0.3),
                (px + self.radius * 0.3, py + self.radius * 0.3),
            ]
            pygame.draw.polygon(screen, COLOR_WHITE, inner_points)

        # Draw shield visualizer if invulnerable
        if self.invulnerable:
            shield_radius = int(self.radius * 1.5)
            # Semi-transparent shield surface
            shield_surf = pygame.Surface((shield_radius * 2, shield_radius * 2), pygame.SRCALPHA)
            
            # Pulsing color
            pulse_val = int(80 + 40 * np.sin(self.invulnerable_timer * 20.0))
            
            # Draw outer dashed ring (simulated by drawing arcs or simple circle)
            pygame.draw.circle(
                shield_surf, 
                (COLOR_CYAN[0], COLOR_CYAN[1], COLOR_CYAN[2], pulse_val), 
                (shield_radius, shield_radius), 
                shield_radius, 
                2
            )
            # Draw filled glowing core
            pygame.draw.circle(
                shield_surf, 
                (COLOR_CYAN[0], COLOR_CYAN[1], COLOR_CYAN[2], int(pulse_val * 0.3)), 
                (shield_radius, shield_radius), 
                shield_radius - 3
            )
            screen.blit(shield_surf, (px - shield_radius, py - shield_radius))
            
            # Draw shield decor line
            rad_angle = np.radians(self.shield_angle)
            dx = int(shield_radius * np.cos(rad_angle))
            dy = int(shield_radius * np.sin(rad_angle))
            pygame.draw.line(
                screen, 
                COLOR_WHITE, 
                (px - dx, py - dy), 
                (px + dx, py + dy), 
                1
            )
