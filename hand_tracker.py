"""Threaded Hand Tracking Pipeline using MediaPipe Hands.

Optimized for low-latency coordinates tracking of the index finger tip.
Includes coordinate smoothing (EMA), margin scaling, and error fallback.
"""

import time
import threading
from typing import Tuple, Optional
import cv2
import numpy as np
import mediapipe as mp
from config import (
    CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT, FLIP_HORIZONTAL,
    MIN_DETECTION_CONFIDENCE, MIN_TRACKING_CONFIDENCE, EMA_ALPHA,
    DEAD_ZONE_PX, WINDOW_WIDTH, WINDOW_HEIGHT
)

class ThreadedCamera:
    """Non-blocking camera frame grabber running on a separate thread."""
    def __init__(self, index: int = CAMERA_INDEX, width: int = CAMERA_WIDTH, height: int = CAMERA_HEIGHT):
        self.index = index
        self.width = width
        self.height = height
        self.cap = cv2.VideoCapture(index)
        
        if self.cap.isOpened():
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            self.grabbed, self.frame = self.cap.read()
        else:
            self.grabbed = False
            self.frame = None
            
        self.running = True
        self.lock = threading.Lock()
        self.thread = threading.Thread(target=self._update_loop, name="CameraThread")
        self.thread.daemon = True
        
        if self.cap.isOpened():
            self.thread.start()

    def _update_loop(self):
        while self.running:
            if not self.cap.isOpened():
                time.sleep(0.1)
                continue
            grabbed, frame = self.cap.read()
            if grabbed:
                with self.lock:
                    self.grabbed = grabbed
                    self.frame = frame
            else:
                time.sleep(0.01)

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """Returns the last grabbed frame in a thread-safe manner."""
        with self.lock:
            if self.frame is not None:
                return self.grabbed, self.frame.copy()
            return False, None

    def is_opened(self) -> bool:
        """Returns whether the camera interface was successfully initialized."""
        return self.cap.isOpened()

    def release(self):
        """Stops the reader thread and releases resources."""
        self.running = False
        if self.thread.is_alive():
            self.thread.join(timeout=1.0)
        if self.cap.isOpened():
            self.cap.release()


class HandTracker:
    """Tracks index finger coordinates using MediaPipe Hands."""
    def __init__(self):
        # Configure MediaPipe hands
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            model_complexity=1, # 0 for speed, 1 for accuracy. 1 is optimized enough and highly stable.
            min_detection_confidence=MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=MIN_TRACKING_CONFIDENCE
        )
        
        # Camera thread
        self.camera = ThreadedCamera()
        
        # State tracking
        self.is_tracking = False
        self.last_raw_x: Optional[float] = None
        self.last_raw_y: Optional[float] = None
        self.smoothed_x: Optional[float] = None
        self.smoothed_y: Optional[float] = None
        
        # Tracking diagnostics
        self.tracking_status = "INITIALIZING"
        self.fps = 0.0
        self.last_frame_time = time.time()
        self.hand_lost_time = time.time()
        self.frames_count = 0
        
        # Active tracking margins (central 70% of webcam frame maps to full game window)
        self.margin_x = 0.15
        self.margin_y = 0.15

        # Enable OpenCV build-in optimizations
        cv2.setUseOptimized(True)

    def update(self) -> Tuple[bool, Optional[Tuple[int, int]], Optional[np.ndarray]]:
        """Processes the next camera frame.
        
        Returns:
            Tuple: (is_tracking_active, (smoothed_x, smoothed_y), resized_preview_frame)
        """
        if not self.camera.is_opened():
            self.is_tracking = False
            self.tracking_status = "NO_WEBCAM"
            return False, None, None

        grabbed, frame = self.camera.read()
        if not grabbed or frame is None:
            self.is_tracking = False
            self.tracking_status = "CAMERA_READ_FAIL"
            return False, None, None

        # Record tracker FPS
        self.frames_count += 1
        current_time = time.time()
        time_diff = current_time - self.last_frame_time
        if time_diff >= 1.0:
            self.fps = self.frames_count / time_diff
            self.frames_count = 0
            self.last_frame_time = current_time

        # Image processing optimization: Resize to lower dimensions for faster hand landmark inference
        # MediaPipe works exceptionally well on lower resolution images (e.g., 320x240)
        h, w = frame.shape[:2]
        proc_w, proc_h = 320, 240
        small_frame = cv2.resize(frame, (proc_w, proc_h), interpolation=cv2.INTER_LINEAR)
        
        # Color conversion
        rgb_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
        
        # Run inference
        results = self.hands.process(rgb_frame)
        
        # Prepare small camera preview for in-game HUD
        preview_frame = cv2.flip(small_frame, 1) if FLIP_HORIZONTAL else small_frame
        
        # Hand tracking parsing
        if results.multi_hand_landmarks:
            self.is_tracking = True
            self.tracking_status = "TRACKING"
            
            # Extract single hand coordinates
            hand_landmarks = results.multi_hand_landmarks[0]
            
            # Draw landmarks directly on our preview frame if tracked
            # We scale back landmarks to draw on the preview
            mp_draw = mp.solutions.drawing_utils
            mp_drawing_styles = mp.solutions.drawing_styles
            mp_draw.draw_landmarks(
                preview_frame,
                hand_landmarks,
                self.mp_hands.HAND_CONNECTIONS,
                mp_drawing_styles.get_default_hand_landmarks_style(),
                mp_drawing_styles.get_default_hand_connections_style()
            )
            
            # Track Index Finger Tip (Landmark 8)
            index_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
            raw_x, raw_y = index_tip.x, index_tip.y
            
            # Mirror horizontally if configured
            if FLIP_HORIZONTAL:
                raw_x = 1.0 - raw_x
                
            self.last_raw_x, self.last_raw_y = raw_x, raw_y
            
            # Map normalized coordinates into full game screen dimensions with margins
            x_scaled = (raw_x - self.margin_x) / (1.0 - 2.0 * self.margin_x)
            y_scaled = (raw_y - self.margin_y) / (1.0 - 2.0 * self.margin_y)
            
            target_x = max(0.0, min(1.0, x_scaled)) * WINDOW_WIDTH
            target_y = max(0.0, min(1.0, y_scaled)) * WINDOW_HEIGHT
            
            # Apply Smoothing (EMA + Dead zone)
            if self.smoothed_x is None or self.smoothed_y is None:
                # Direct snap if first frame or recovered from long tracking loss
                self.smoothed_x = target_x
                self.smoothed_y = target_y
            else:
                # Check for massive jumps (sudden re-entry of hand). If too large, teleport.
                dist = np.hypot(target_x - self.smoothed_x, target_y - self.smoothed_y)
                if dist > 300:
                    self.smoothed_x = target_x
                    self.smoothed_y = target_y
                else:
                    # Apply dead zone: ignore micro-movements
                    if dist > DEAD_ZONE_PX:
                        self.smoothed_x = (EMA_ALPHA * target_x) + ((1.0 - EMA_ALPHA) * self.smoothed_x)
                        self.smoothed_y = (EMA_ALPHA * target_y) + ((1.0 - EMA_ALPHA) * self.smoothed_y)
        else:
            # Tracking lost
            if self.is_tracking:
                self.is_tracking = False
                self.hand_lost_time = time.time()
            self.tracking_status = "LOST"
            
            # We preserve last smoothed coordinates briefly for interpolation continuity, 
            # but indicate tracking is inactive

        coords = None
        if self.smoothed_x is not None and self.smoothed_y is not None:
            coords = (int(self.smoothed_x), int(self.smoothed_y))

        return self.is_tracking, coords, preview_frame

    def reset_smoothing(self):
        """Forces the smoothing filter to reset on next frame (prevents gliding)."""
        self.smoothed_x = None
        self.smoothed_y = None

    def release(self):
        """Cleans up the tracker state and camera thread."""
        self.hands.close()
        self.camera.release()
