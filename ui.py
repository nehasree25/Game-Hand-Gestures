"""Elegant UI Components, HUD, and State Screens.

Implements modern retro-neon design systems, hover-scale buttons, 
glassmorphic transparent overlays, and live camera feed frames.
"""

import time
from typing import Tuple, List, Optional, Callable
import pygame
import cv2
import numpy as np
from config import (
    WINDOW_WIDTH, WINDOW_HEIGHT, COLOR_CYAN, COLOR_PINK, COLOR_GOLD,
    COLOR_GREEN, COLOR_RED, COLOR_WHITE, COLOR_MUTED, FONT_NAME, FONT_TITLE,
    COLOR_PANEL_BG, COLOR_BORDER
)

def get_font(name: str, size: int, bold: bool = False) -> pygame.font.Font:
    """Safely loads a system font, falling back to default if unavailable."""
    # List of ideal fonts for fallback
    fonts = [name, "Segoe UI", "Century Gothic", "Arial", "sans-serif"]
    for f in fonts:
        try:
            return pygame.font.SysFont(f, size, bold=bold)
        except:
            continue
    return pygame.font.Font(None, size)


def draw_glass_panel(
    screen: pygame.Surface, 
    rect: Tuple[int, int, int, int], 
    bg_color: Tuple[int, int, int, int] = COLOR_PANEL_BG, 
    border_color: Tuple[int, int, int, int] = COLOR_BORDER, 
    border_width: int = 1, 
    corner_radius: int = 12
):
    """Draws a semi-transparent panel with a border and rounded corners."""
    x, y, w, h = rect
    panel = pygame.Surface((w, h), pygame.SRCALPHA)
    
    # Translucent background fill
    pygame.draw.rect(panel, bg_color, (0, 0, w, h), border_radius=corner_radius)
    # Translucent outline border
    pygame.draw.rect(panel, border_color, (0, 0, w, h), width=border_width, border_radius=corner_radius)
    
    screen.blit(panel, (x, y))


class UIButton:
    """An interactive UI button with hover animations and audio hover clicks."""
    def __init__(
        self, 
        x: int, 
        y: int, 
        w: int, 
        h: int, 
        text: str, 
        font: pygame.font.Font,
        base_color: Tuple[int, int, int] = COLOR_CYAN,
        hover_color: Tuple[int, int, int] = COLOR_WHITE,
        callback: Optional[Callable] = None
    ):
        self.rect = pygame.Rect(x - w // 2, y - h // 2, w, h)
        self.text = text
        self.font = font
        self.base_color = base_color
        self.hover_color = hover_color
        self.callback = callback
        
        # Animations
        self.is_hovered = False
        self.scale_factor = 1.0
        self.sound_played = False

    def update(self, mouse_pos: Tuple[int, int], sound_synth=None) -> bool:
        """Updates hover states and scale animations. Returns True on hover state change."""
        previously_hovered = self.is_hovered
        self.is_hovered = self.rect.collidepoint(mouse_pos)
        
        # Easing scale factor
        target_scale = 1.05 if self.is_hovered else 1.0
        self.scale_factor += (target_scale - self.scale_factor) * 0.25
        
        # Play tiny hover tick sound on transition
        if self.is_hovered and not previously_hovered:
            if sound_synth:
                sound_synth.play_hover()
                
        return self.is_hovered

    def check_click(self, mouse_pos: Tuple[int, int]) -> bool:
        """Triggers callback if the button is clicked."""
        if self.rect.collidepoint(mouse_pos):
            if self.callback:
                self.callback()
            return True
        return False

    def draw(self, screen: pygame.Surface):
        """Draws the button with active scale transformations."""
        # Calculate scaled dimensions
        w = int(self.rect.width * self.scale_factor)
        h = int(self.rect.height * self.scale_factor)
        cx, cy = self.rect.center
        
        draw_rect = pygame.Rect(cx - w // 2, cy - h // 2, w, h)
        
        # Pick colors
        color = self.hover_color if self.is_hovered else self.base_color
        panel_color = (color[0], color[1], color[2], 25 if self.is_hovered else 10)
        border_color = (color[0], color[1], color[2], 220 if self.is_hovered else 150)
        
        # Glass backing
        draw_glass_panel(
            screen, 
            (draw_rect.x, draw_rect.y, draw_rect.width, draw_rect.height),
            bg_color=panel_color,
            border_color=border_color,
            border_width=2 if self.is_hovered else 1,
            corner_radius=8
        )
        
        # Render text
        text_surf = self.font.render(self.text, True, color)
        tw, th = text_surf.get_size()
        screen.blit(text_surf, (cx - tw // 2, cy - th // 2))


class GameUI:
    """Manages full screen visual assets, overlays, and hud layers."""
    def __init__(self):
        # Cache standard fonts
        self.font_title = get_font(FONT_TITLE, 52, bold=True)
        self.font_subtitle = get_font(FONT_TITLE, 28, bold=True)
        self.font_medium = get_font(FONT_NAME, 22, bold=True)
        self.font_hud = get_font(FONT_NAME, 20, bold=True)
        self.font_small = get_font(FONT_NAME, 14)
        
        # Floating pulse timers for UI glowing effects
        self.pulse_time = 0.0

    def update(self, dt: float):
        """Ticks the pulse values for glow animations."""
        self.pulse_time += dt * 4.0

    def draw_bg_grid(self, screen: pygame.Surface, offset_y: float):
        """Draws a scrolling grid in the background to simulate forward velocity."""
        grid_spacing = 64
        scroll = int(offset_y) % grid_spacing
        
        # Vertical grid lines
        for x in range(0, WINDOW_WIDTH, grid_spacing):
            pygame.draw.line(
                screen, 
                (20, 16, 40), 
                (x, 0), 
                (x, WINDOW_HEIGHT)
            )
            
        # Scrolling horizontal grid lines
        for y in range(-grid_spacing, WINDOW_HEIGHT + grid_spacing, grid_spacing):
            draw_y = y + scroll
            pygame.draw.line(
                screen, 
                (20, 16, 40), 
                (0, draw_y), 
                (WINDOW_WIDTH, draw_y)
            )

    def draw_hud(
        self, 
        screen: pygame.Surface, 
        score: int, 
        high_score: int, 
        combo: int, 
        lives: int, 
        fps: float, 
        tracking_status: str,
        webcam_frame: Optional[np.ndarray],
        tracker_fps: float,
        control_mode: str
    ):
        """Draws the HUD overlays: stats panel, lives count, and webcam feeds."""
        # Top-left HUD Card (Score, High Score, Combo)
        draw_glass_panel(screen, (20, 20, 260, 105))
        
        score_text = self.font_hud.render(f"SCORE: {score}", True, COLOR_CYAN)
        hs_text = self.font_small.render(f"HIGH SCORE: {high_score}", True, COLOR_MUTED)
        
        screen.blit(score_text, (35, 30))
        screen.blit(hs_text, (35, 60))
        
        # Draw Combo text with a pulse when active
        if combo > 1:
            pulse = 1.0 + 0.1 * np.sin(self.pulse_time * 2.0)
            combo_surf = get_font(FONT_NAME, int(18 * pulse), bold=True).render(
                f"COMBO: x{combo}", True, COLOR_GOLD
            )
            screen.blit(combo_surf, (35, 80))

        # Top-Right HUD Card (Lives Icons)
        draw_glass_panel(screen, (WINDOW_WIDTH - 190, 20, 170, 60))
        
        # Draw lives as glowing circles/hearts
        for i in range(3): # Max initial lives
            lx = WINDOW_WIDTH - 150 + i * 40
            ly = 50
            if i < lives:
                # Active neon life dot
                pygame.draw.circle(screen, COLOR_PINK, (lx, ly), 10)
                pygame.draw.circle(screen, COLOR_WHITE, (lx, ly), 4)
            else:
                # Lost life skeleton ring
                pygame.draw.circle(screen, COLOR_BORDER[:3], (lx, ly), 10, 1)

        # Bottom-Left Diagnostics (FPS & Status Indicator)
        draw_glass_panel(screen, (20, WINDOW_HEIGHT - 70, 230, 50))
        
        # Decide status indicators
        if control_mode == "MOUSE":
            status_color = COLOR_GOLD
            status_lbl = "MOUSE CONTROL"
        elif tracking_status == "TRACKING":
            status_color = COLOR_GREEN
            status_lbl = "WEBCAM TRACKING"
        else:
            # Pulsing lost alert
            pulse_alpha = int(128 + 127 * np.sin(self.pulse_time * 3.0))
            status_color = (COLOR_RED[0], COLOR_RED[1], COLOR_RED[2])
            status_lbl = "TRACKING LOST"
            
        # Draw color beacon
        by = WINDOW_HEIGHT - 45
        if control_mode == "WEBCAM" and tracking_status == "LOST":
            pulse_rad = 7 + 2 * np.sin(self.pulse_time * 2.0)
            # Pulse ring
            pulse_surf = pygame.Surface((30, 30), pygame.SRCALPHA)
            pygame.draw.circle(pulse_surf, (COLOR_RED[0], COLOR_RED[1], COLOR_RED[2], pulse_alpha), (15, 15), int(pulse_rad))
            screen.blit(pulse_surf, (35 - 15, by - 15))
        else:
            pygame.draw.circle(screen, status_color, (35, by), 7)
            
        # Draw status text
        lbl_surf = self.font_small.render(status_lbl, True, status_color)
        fps_surf = self.font_small.render(f"GAME FPS: {int(fps)} | CAM: {int(tracker_fps)}", True, COLOR_MUTED)
        
        screen.blit(lbl_surf, (55, by - 15))
        screen.blit(fps_surf, (55, by + 1))

        # Bottom-Right Webcam Live Frame
        if control_mode == "WEBCAM" and webcam_frame is not None:
            # Rescaled feed measurements
            cam_w, cam_h = 160, 120
            # Border frame coordinates
            bx = WINDOW_WIDTH - cam_w - 30
            by = WINDOW_HEIGHT - cam_h - 30
            
            # Glass border panel
            draw_glass_panel(screen, (bx - 5, by - 22, cam_w + 10, cam_h + 27))
            
            # Label
            cam_lbl = self.font_small.render("LIVE FEED", True, COLOR_CYAN)
            screen.blit(cam_lbl, (bx + 2, by - 18))
            
            # Convert NumPy OpenCV frame to Pygame Surface
            frame_rgb = cv2.cvtColor(webcam_frame, cv2.COLOR_BGR2RGB)
            raw_surf = pygame.image.frombuffer(
                frame_rgb.tobytes(), (frame_rgb.shape[1], frame_rgb.shape[0]), 'RGB'
            )
            
            # Resize
            scaled_surf = pygame.transform.scale(raw_surf, (cam_w, cam_h))
            
            # Render webcam image
            screen.blit(scaled_surf, (bx, by))
            
            # Draw thin cybernetic border over image
            pygame.draw.rect(screen, COLOR_BORDER[:3], (bx, by, cam_w, cam_h), 1)

    def draw_menu(self, screen: pygame.Surface, buttons: List[UIButton]):
        """Draws the Main Menu layout card and title texts."""
        cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
        
        # Center glass container card
        card_w, card_h = 440, 480
        draw_glass_panel(screen, (cx - card_w // 2, cy - card_h // 2 - 20, card_w, card_h))
        
        # Title text with secondary shadow for neon glow effect
        title_val = "NEON TRACER"
        title_surf = self.font_title.render(title_val, True, COLOR_CYAN)
        tw, th = title_surf.get_size()
        
        # Shadow / Glow
        shadow_surf = self.font_title.render(title_val, True, (COLOR_CYAN[0], COLOR_CYAN[1], COLOR_CYAN[2], 100))
        for ox, oy in [(-2, -2), (2, -2), (-2, 2), (2, 2)]:
            screen.blit(shadow_surf, (cx - tw // 2 + ox, cy - card_h // 2 + 30 + oy))
            
        screen.blit(title_surf, (cx - tw // 2, cy - card_h // 2 + 30))
        
        # Subtitle
        sub_surf = self.font_small.render("ULTRA-SMOOTH INDEX TRACKING GAME", True, COLOR_MUTED)
        sw, sh = sub_surf.get_size()
        screen.blit(sub_surf, (cx - sw // 2, cy - card_h // 2 + 95))
        
        # Draw buttons
        for btn in buttons:
            btn.draw(screen)

    def draw_instructions(self, screen: pygame.Surface, back_btn: UIButton):
        """Draws gameplay instructions screen."""
        cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
        
        card_w, card_h = 700, 520
        draw_glass_panel(screen, (cx - card_w // 2, cy - card_h // 2 - 10, card_w, card_h))
        
        # Title
        title_surf = self.font_subtitle.render("HOW TO PLAY", True, COLOR_GOLD)
        tw, th = title_surf.get_size()
        screen.blit(title_surf, (cx - tw // 2, cy - card_h // 2 + 25))
        
        # Instruction lines
        lines = [
            ("1. Web Camera Setup:", COLOR_CYAN),
            ("Place your web camera in a well-lit area. Ensure your face and hand are visible.", COLOR_WHITE),
            ("Use your INDEX FINGER TIP to guide the cyan player ship on the screen.", COLOR_WHITE),
            ("", COLOR_WHITE),
            ("2. Core Gameplay:", COLOR_CYAN),
            ("Avoid pink jagged obstacles. Colliding with them reduces your lives.", COLOR_WHITE),
            ("Collect golden rotating coins. They increase your score and combo.", COLOR_WHITE),
            ("Coins are magnetic: they pull toward you automatically if you are near.", COLOR_WHITE),
            ("", COLOR_WHITE),
            ("3. Interactive Pause / Fallback:", COLOR_CYAN),
            ("If hand tracking is lost for 1.5 seconds, the game pauses automatically.", COLOR_WHITE),
            ("Move your hand back in front of the camera to resume playing.", COLOR_WHITE),
            ("You can press 'M' on the menu to toggle mouse fallback if no webcam is present.", COLOR_WHITE),
            ("Press 'P' or 'SPACE' to pause manually.", COLOR_WHITE)
        ]
        
        start_y = cy - card_h // 2 + 80
        for line, color in lines:
            text_surf = self.font_small.render(line, True, color)
            screen.blit(text_surf, (cx - card_w // 2 + 50, start_y))
            start_y += 24 if line else 12
            
        # Draw back button
        back_btn.draw(screen)

    def draw_game_over(self, screen: pygame.Surface, score: int, high_score: int, buttons: List[UIButton]):
        """Draws game over stats screen with high score alerts."""
        cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
        
        card_w, card_h = 440, 450
        draw_glass_panel(screen, (cx - card_w // 2, cy - card_h // 2 - 20, card_w, card_h))
        
        # Title
        title_surf = self.font_subtitle.render("MISSION FAILURE", True, COLOR_PINK)
        tw, th = title_surf.get_size()
        screen.blit(title_surf, (cx - tw // 2, cy - card_h // 2 + 35))
        
        # Scores panel
        score_surf = self.font_title.render(str(score), True, COLOR_CYAN)
        sw, sh = score_surf.get_size()
        screen.blit(score_surf, (cx - sw // 2, cy - card_h // 2 + 105))
        
        lbl_surf = self.font_small.render("FINAL SCORE", True, COLOR_MUTED)
        lw, lh = lbl_surf.get_size()
        screen.blit(lbl_surf, (cx - lw // 2, cy - card_h // 2 + 85))
        
        # High score announcement
        if score >= high_score and score > 0:
            pulse = 1.0 + 0.05 * np.sin(self.pulse_time * 3.0)
            hs_font = get_font(FONT_TITLE, int(20 * pulse), bold=True)
            hs_lbl = hs_font.render("NEW HIGH SCORE!", True, COLOR_GOLD)
        else:
            hs_lbl = self.font_medium.render(f"HIGH SCORE: {high_score}", True, COLOR_WHITE)
            
        hsw, hsh = hs_lbl.get_size()
        screen.blit(hs_lbl, (cx - hsw // 2, cy - card_h // 2 + 185))
        
        # Draw buttons
        for btn in buttons:
            btn.draw(screen)

    def draw_pause_overlay(self, screen: pygame.Surface, control_mode: str):
        """Draws pause overlay blur screen."""
        # Draw dark translucent backdrop
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 7, 16, 180))
        screen.blit(overlay, (0, 0))
        
        cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
        
        # Draw central info box
        card_w, card_h = 360, 200
        draw_glass_panel(screen, (cx - card_w // 2, cy - card_h // 2, card_w, card_h))
        
        # Header
        hdr_surf = self.font_subtitle.render("GAME PAUSED", True, COLOR_GOLD)
        hw, hh = hdr_surf.get_size()
        screen.blit(hdr_surf, (cx - hw // 2, cy - card_h // 2 + 30))
        
        # Info
        if control_mode == "WEBCAM":
            lines = [
                "Index finger tracking suspended.",
                "Return index finger to camera frame",
                "or press 'SPACE' to resume."
            ]
        else:
            lines = [
                "Mouse input suspended.",
                "Press 'SPACE' or click to resume."
            ]
            
        start_y = cy - card_h // 2 + 85
        for line in lines:
            line_surf = self.font_small.render(line, True, COLOR_WHITE)
            lw, lh = line_surf.get_size()
            screen.blit(line_surf, (cx - lw // 2, start_y))
            start_y += 22
