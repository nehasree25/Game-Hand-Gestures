"""Visual Effects: Particle Systems, Floating Text, and Screen Shake.

Provides polished visual feedbacks: screen offsets for collisions, 
floating fading neon texts, and particle explosions with customized decays.
"""

import random
from typing import List, Tuple
import pygame
import numpy as np
from config import (
    COLOR_CYAN, COLOR_PINK, COLOR_GOLD, COLOR_WHITE
)

class Particle:
    """A single particle in a visual explosion or trail."""
    def __init__(
        self, 
        x: float, 
        y: float, 
        vx: float, 
        vy: float, 
        color: Tuple[int, int, int], 
        radius: float, 
        lifetime: float
    ):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.radius = radius
        self.max_lifetime = lifetime
        self.lifetime = lifetime
        
    def update(self, dt: float):
        """Updates particle coordinates and decays size/lifetime."""
        self.x += self.vx * (60.0 * dt)
        self.y += self.vy * (60.0 * dt)
        self.lifetime -= dt
        
    def is_dead(self) -> bool:
        """Returns True if the particle lifetime is exhausted."""
        return self.lifetime <= 0.0

    def draw(self, screen: pygame.Surface):
        """Draws the particle with a soft transparency decay."""
        life_ratio = max(0.0, min(1.0, self.lifetime / self.max_lifetime))
        alpha = int(255 * life_ratio)
        current_rad = int(max(1.0, self.radius * life_ratio))
        
        # Pygame requires SRCALPHA surface for drawing transparency
        surf = pygame.Surface((current_rad * 2, current_rad * 2), pygame.SRCALPHA)
        pygame.draw.circle(
            surf,
            (self.color[0], self.color[1], self.color[2], alpha),
            (current_rad, current_rad),
            current_rad
        )
        screen.blit(surf, (int(self.x) - current_rad, int(self.y) - current_rad))


class FloatingText:
    """Text popup that drifts upwards and fades out (e.g. score changes)."""
    def __init__(
        self, 
        x: float, 
        y: float, 
        text: str, 
        color: Tuple[int, int, int], 
        font: pygame.font.Font,
        lifetime: float = 1.0
    ):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.font = font
        self.max_lifetime = lifetime
        self.lifetime = lifetime
        
        # Drift upward speed
        self.vy = -1.2 * random.uniform(0.85, 1.25)
        self.vx = random.uniform(-0.4, 0.4)

    def update(self, dt: float):
        """Moves text upwards and ticks down life."""
        self.y += self.vy * (60.0 * dt)
        self.x += self.vx * (60.0 * dt)
        self.lifetime -= dt

    def is_dead(self) -> bool:
        """Returns True if text lifetime has completed."""
        return self.lifetime <= 0.0

    def draw(self, screen: pygame.Surface):
        """Draws the text with a fade-out transparency overlay."""
        life_ratio = max(0.0, min(1.0, self.lifetime / self.max_lifetime))
        alpha = int(255 * life_ratio)
        
        # Render text onto standard surface
        txt_surf = self.font.render(self.text, True, self.color)
        
        # Create transparent surface to apply alpha fade
        w, h = txt_surf.get_size()
        alpha_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        alpha_surf.fill((255, 255, 255, alpha))
        
        # Blit text with alpha modulation
        txt_surf.blit(alpha_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        
        # Blit to screen centered at (x, y)
        screen.blit(txt_surf, (int(self.x) - w // 2, int(self.y) - h // 2))


class ScreenShake:
    """Manages offset offsets to simulate camera shake on impacts."""
    def __init__(self):
        self.intensity = 0.0
        self.decay = 0.82  # Multiplier per update step
        self.offset_x = 0.0
        self.offset_y = 0.0

    def trigger(self, force: float = 10.0):
        """Triggers a shake with a specific intensity."""
        self.intensity = force

    def update(self, dt: float):
        """Computes current frame offset offsets and decays shake intensity."""
        if self.intensity > 0.5:
            # Generate random offsets within intensity bounds
            self.offset_x = random.uniform(-self.intensity, self.intensity)
            self.offset_y = random.uniform(-self.intensity, self.intensity)
            # Frame-rate independent decay
            self.intensity *= self.decay ** (dt * 60.0)
        else:
            self.intensity = 0.0
            self.offset_x = 0.0
            self.offset_y = 0.0


class EffectManager:
    """Consolidated manager tracking all active particles and texts."""
    def __init__(self):
        self.particles: List[Particle] = []
        self.floating_texts: List[FloatingText] = []
        self.shake = ScreenShake()

    def trigger_coin_pickup(self, x: float, y: float):
        """Spawns glowing gold burst particles."""
        # 12-16 particles
        for _ in range(random.randint(12, 16)):
            angle = random.uniform(0.0, 2.0 * np.pi)
            speed = random.uniform(1.5, 4.5)
            vx = speed * np.cos(angle)
            vy = speed * np.sin(angle)
            
            radius = random.uniform(3.0, 6.0)
            lifetime = random.uniform(0.3, 0.6)
            
            self.particles.append(
                Particle(x, y, vx, vy, COLOR_GOLD, radius, lifetime)
            )

    def trigger_player_hit(self, x: float, y: float):
        """Spawns dramatic pink and cyan explosion particles and camera shake."""
        # Hard shake
        self.shake.trigger(16.0)
        
        # 25-35 particles
        for _ in range(random.randint(25, 35)):
            angle = random.uniform(0.0, 2.0 * np.pi)
            speed = random.uniform(2.0, 7.0)
            vx = speed * np.cos(angle)
            vy = speed * np.sin(angle)
            
            # Blend pink and cyan particles
            color = random.choice([COLOR_PINK, COLOR_CYAN, COLOR_WHITE])
            radius = random.uniform(4.0, 8.0)
            lifetime = random.uniform(0.4, 0.85)
            
            self.particles.append(
                Particle(x, y, vx, vy, color, radius, lifetime)
            )

    def trigger_obstacle_destroy(self, x: float, y: float):
        """Spawns pink rock debris particles."""
        # Light shake
        self.shake.trigger(6.0)
        
        for _ in range(random.randint(10, 15)):
            angle = random.uniform(0.0, 2.0 * np.pi)
            speed = random.uniform(1.0, 3.5)
            vx = speed * np.cos(angle)
            vy = speed * np.sin(angle)
            
            radius = random.uniform(2.0, 5.0)
            lifetime = random.uniform(0.3, 0.5)
            
            self.particles.append(
                Particle(x, y, vx, vy, COLOR_PINK, radius, lifetime)
            )

    def add_floating_text(
        self, 
        x: float, 
        y: float, 
        text: str, 
        color: Tuple[int, int, int], 
        font: pygame.font.Font
    ):
        """Adds a new floating text message."""
        self.floating_texts.append(FloatingText(x, y, text, color, font))

    def update(self, dt: float):
        """Updates all tracking sub-components."""
        # Particles
        self.particles = [p for p in self.particles if not p.is_dead()]
        for p in self.particles:
            p.update(dt)
            
        # Floating text
        self.floating_texts = [ft for ft in self.floating_texts if not ft.is_dead()]
        for ft in self.floating_texts:
            ft.update(dt)
            
        # Camera shake
        self.shake.update(dt)

    def draw(self, screen: pygame.Surface):
        """Draws active particles and texts onto target surface."""
        for p in self.particles:
            p.draw(screen)
        for ft in self.floating_texts:
            ft.draw(screen)
