"""Obstacle Objects falling from the sky.

Generates spinning, vector-outlined polygonal obstacles (asteroids)
with difficulty-linked speeds and precise circular collision hitboxes.
"""

import random
from typing import List, Tuple
import pygame
import numpy as np
from config import (
    WINDOW_WIDTH, WINDOW_HEIGHT, COLOR_PINK, COLOR_MUTED
)

class Obstacle:
    """A falling danger object that the player must avoid."""
    def __init__(self, speed: float):
        self.radius = random.randint(18, 38)
        self.collision_radius = self.radius * 0.8
        
        # Position initialization (just above the screen top boundary)
        self.x = float(random.randint(self.radius, WINDOW_WIDTH - self.radius))
        self.y = float(-self.radius * 2)
        
        # Speed dynamics
        self.speed_y = speed * random.uniform(0.85, 1.25)
        self.speed_x = random.uniform(-1.0, 1.0) # Slight drift
        
        # Rotational state
        self.angle = 0.0
        self.rotation_speed = random.uniform(-120.0, 120.0) # Degrees per second
        
        # Generate random jagged shape vertices (normalized around center 0,0)
        self.num_vertices = random.randint(5, 8)
        self.raw_vertices = []
        for i in range(self.num_vertices):
            # Equal angle spacing with randomized radius for jaggedness
            angle_rad = (i / self.num_vertices) * 2.0 * np.pi
            vertex_r = self.radius * random.uniform(0.7, 1.1)
            vx = vertex_r * np.cos(angle_rad)
            vy = vertex_r * np.sin(angle_rad)
            self.raw_vertices.append((vx, vy))

    def update(self, dt: float):
        """Updates coordinates and rotates the obstacle."""
        self.y += self.speed_y * dt * 60.0 # Standardize to target frame scaling
        self.x += self.speed_x * dt * 60.0
        
        # Update rotation angle
        self.angle += self.rotation_speed * dt
        if self.angle >= 360.0:
            self.angle -= 360.0
        elif self.angle < 0.0:
            self.angle += 360.0
            
        # Clamp x to screen borders
        if self.x < self.radius:
            self.x = self.radius
            self.speed_x *= -1 # Bounce
        elif self.x > WINDOW_WIDTH - self.radius:
            self.x = WINDOW_WIDTH - self.radius
            self.speed_x *= -1 # Bounce

    def is_off_screen(self) -> bool:
        """Returns True if the obstacle is completely below the viewport."""
        return self.y > WINDOW_HEIGHT + self.radius * 2

    def collides_with(self, px: float, py: float, p_rad: float) -> bool:
        """Checks for circle-circle collision overlap."""
        distance = np.hypot(self.x - px, self.y - py)
        return distance < (self.collision_radius + p_rad)

    def draw(self, screen: pygame.Surface):
        """Draws the obstacle using retro vector glowing polygons."""
        # Precompute rotation matrix for vertex points
        rad = np.radians(self.angle)
        cos_a, sin_a = np.cos(rad), np.sin(rad)
        
        rotated_points = []
        for vx, vy in self.raw_vertices:
            # Rotation transformation
            rx = vx * cos_a - vy * sin_a
            ry = vx * sin_a + vy * cos_a
            # Translate to screen coordinates
            rotated_points.append((int(self.x + rx), int(self.y + ry)))

        # Draw filled core with transparency (glassmorphism overlay style)
        core_surf = pygame.Surface((self.radius * 2.5, self.radius * 2.5), pygame.SRCALPHA)
        local_points = []
        cx, cy = self.radius * 1.25, self.radius * 1.25
        for vx, vy in self.raw_vertices:
            rx = vx * cos_a - vy * sin_a
            ry = vx * sin_a + vy * cos_a
            local_points.append((cx + rx, cy + ry))
            
        # Draw translucent background polygon
        pygame.draw.polygon(core_surf, (COLOR_PINK[0], COLOR_PINK[1], COLOR_PINK[2], 25), local_points)
        screen.blit(core_surf, (int(self.x - cx), int(self.y - cy)))
        
        # Draw glowing neon magenta polygon outlines
        pygame.draw.polygon(screen, COLOR_PINK, rotated_points, 2)
        
        # Draw a small inner crater/core detail
        if len(rotated_points) >= 3:
            crater_points = [
                ((self.x + (pt[0] - self.x) * 0.35), (self.y + (pt[1] - self.y) * 0.35))
                for pt in rotated_points[::2]
            ]
            pygame.draw.polygon(screen, COLOR_MUTED, crater_points, 1)
