"""Coin Collectibles and Magnetic Attraction Logic.

Implements glowing golden spinning coins that pulse via sine wave scale adjustments
and apply vector attraction to pull toward the player when in proximity range.
"""

import random
import pygame
import numpy as np
from config import (
    WINDOW_WIDTH, WINDOW_HEIGHT, COLOR_GOLD, COLOR_WHITE,
    MAGNET_DISTANCE_PX, MAGNET_FORCE
)

class Coin:
    """A glowing coin the player collects for scores and combo additions."""
    def __init__(self):
        self.radius = 14
        self.collision_radius = 16
        
        # Position initialization
        self.x = float(random.randint(self.radius, WINDOW_WIDTH - self.radius))
        self.y = float(-self.radius * 2)
        
        # Normal fall speed
        self.speed_y = random.uniform(2.5, 4.0)
        
        # Magnetic/attraction velocities
        self.vel_x = 0.0
        self.vel_y = 0.0
        
        # Visual pulsing and rotation angle
        self.pulse_timer = random.uniform(0.0, 10.0)
        self.angle = 0.0
        self.rotation_speed = random.uniform(60.0, 120.0) # Degrees per second
        self.pulse_speed = random.uniform(5.0, 8.0)

    def update(self, dt: float, player_x: float, player_y: float):
        """Updates coin coordinates, tracking player distance for magnet attraction."""
        self.pulse_timer += dt * self.pulse_speed
        self.angle += self.rotation_speed * dt
        if self.angle >= 360:
            self.angle -= 360

        # Magnetism check
        dist = np.hypot(self.x - player_x, self.y - player_y)
        if dist < MAGNET_DISTANCE_PX:
            # Sucked towards the player
            # Calculate unit vector pointing to player
            dx = player_x - self.x
            dy = player_y - self.y
            
            # Accelerate towards player using magnet force
            self.x += dx * MAGNET_FORCE * (60.0 * dt)
            self.y += dy * MAGNET_FORCE * (60.0 * dt)
        else:
            # Normal drift down
            self.y += self.speed_y * dt * 60.0

    def is_off_screen(self) -> bool:
        """Returns True if the coin is completely below the viewport."""
        return self.y > WINDOW_HEIGHT + self.radius * 2

    def collides_with(self, px: float, py: float, p_rad: float) -> bool:
        """Checks for collision with the player."""
        distance = np.hypot(self.x - px, self.y - py)
        return distance < (self.collision_radius + p_rad)

    def draw(self, screen: pygame.Surface):
        """Draws the coin with pulsing golden vector circles and stars."""
        cx, cy = int(self.x), int(self.y)
        
        # Calculate pulse scale: oscillating between 0.85 and 1.15
        pulse_scale = 1.0 + 0.15 * np.sin(self.pulse_timer)
        current_rad = int(self.radius * pulse_scale)
        
        # Draw outer glowing halo using alpha surface
        halo_radius = int(current_rad * 1.8)
        halo_surf = pygame.Surface((halo_radius * 2, halo_radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(
            halo_surf, 
            (COLOR_GOLD[0], COLOR_GOLD[1], COLOR_GOLD[2], 40), 
            (halo_radius, halo_radius), 
            halo_radius
        )
        screen.blit(halo_surf, (cx - halo_radius, cy - halo_radius))
        
        # Draw golden double circles (retro neon theme)
        pygame.draw.circle(screen, COLOR_GOLD, (cx, cy), current_rad, 2)
        pygame.draw.circle(screen, COLOR_GOLD, (cx, cy), int(current_rad * 0.65), 1)
        
        # Draw rotating interior star/diamond
        rad_angle = np.radians(self.angle)
        diamond_points = []
        for i in range(4):
            # Form a 4-pointed star
            star_angle = rad_angle + (i * np.pi / 2.0)
            length = current_rad * 0.45
            # Make alternates shorter for a star effect
            if i % 2 == 1:
                length = current_rad * 0.22
            dx = length * np.cos(star_angle)
            dy = length * np.sin(star_angle)
            diamond_points.append((cx + dx, cy + dy))
            
        pygame.draw.polygon(screen, COLOR_WHITE, diamond_points)
