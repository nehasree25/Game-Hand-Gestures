# Ultra-Smooth Finger Tracking Game

A highly responsive, production-quality gesture-controlled arcade game built using **Python, OpenCV, MediaPipe, and Pygame**. Control a neon spaceship with your index finger in real time to collect gold coins and dodge magenta obstacles!

---

## 🚀 Key Features

* **Zero-Jitter Finger Tracking:** Integrates dynamic Exponential Moving Average (EMA) and dead-zone filtering to eliminate hand tremors.
* **Non-Blocking Multithreading:** Dedicated background camera threads decouple camera frames from the main game loop, ensuring a lock-free 60 FPS gameplay.
* **Frame-Rate Independent Movement:** Linear interpolation (Lerp) calculations use delta-time to standardize spaceship transitions.
* **Adaptive Difficulty:** Spawning frequency and obstacle speeds scale up dynamically as your score increases.
* **Robust Fallback Mode:** Seamlessly falls back to smooth mouse-controlled navigation if a webcam is missing or if hand tracking is temporarily lost.
* **No External Assets Required:** Audio effects (pickups, explosions, levels, state hover changes) are synthesized programmatically at runtime using Pygame sndarray and NumPy waveforms.

---

## 🛠️ Architecture and Folder Structure

```text
finger_tracking_game/
│
├── requirements.txt         # Package dependencies
├── setup.py                 # Setup verification and dependency installer
├── main.py                  # Entry point script
├── config.py                # Global settings (confidences, speeds, neon palette colors)
├── hand_tracker.py          # Multithreaded webcam handler and MediaPipe pipeline
├── player.py                # Player ship logic, trail renderers, and shield states
├── obstacle.py              # Asteroid vector structures and collision box calculations
├── coin.py                  # Golden coin pulse animation and magnet attraction mechanics
├── effects.py               # Particle systems, float texts, and camera shake managers
├── ui.py                    # HUD, glassmorphism templates, and button systems
├── sound.py                 # Dynamic retro sound synthesizer
└── README.md                # Installation and details document
```

---

## 📐 Mathematical Optimizations

### 1. Coordinate Smoothing (Exponential Moving Average)
Raw hand landmark coordinates are noisy due to sensor tolerances. We apply EMA smoothing:
$$X_{smooth} = \alpha \cdot X_{raw} + (1 - \alpha) \cdot X_{smooth, prev}$$
Where $\alpha = 0.18$ represents the balance between latency and smoothing. 

### 2. Micro-Jitter Filter (Dead-Zone)
If the coordinate offset is below $4\text{px}$ ($\text{distance} < \text{DEAD\_ZONE}$), the input is ignored. This keeps the ship completely stationary when your finger is held still.

### 3. Frame-Rate Independent Easing
To make the ship slide towards the finger coordinate at a consistent speed across variable computer loads, the interpolation factor is calculated as:
$$\text{Lerp Factor} = 1 - (1 - \text{Lerp Speed})^{\Delta t \cdot \text{Target FPS}}$$

### 4. Active Area Scaling (Margins)
To avoid stretching your arm to the outer limits of your webcam field of view, the center $70\%$ area of the camera frame maps to the full $100\%$ width/height of the game screen, clamping at the boundaries.

---

## 📦 Installation & Setup

1. **Verify Python Installation:**
   Make sure you have Python 3.8 or higher installed on your computer.

2. **Run Pre-Flight Validation (Recommended):**
   Run the setup script which checks your Python environment, verifies imports, checks camera access, and automatically installs missing requirements:
   ```bash
   python setup.py
   ```

3. **Manual Install (Alternative):**
   If you prefer to install packages manually, run:
   ```bash
   pip install -r requirements.txt
   ```

---

## 🎮 How to Play

1. **Start the Game:**
   ```bash
   python main.py
   ```
2. **Control System:**
   * **Webcam Mode (Default):** Raise your hand in front of the camera. The game tracks your **index finger tip**. Move your finger to guide the cyan vector ship.
   * **Mouse Mode Fallback:** If your camera is disabled or missing, the game falls back to mouse tracking. Press **'M'** on the Main Menu to manually toggle control modes.
3. **Gameplay Mechanics:**
   * **Dodge Pink Asteroids:** Colliding with obstacles costs you 1 life and resets your score combo.
   * **Collect Gold Coins:** Picking up coins increases score and scales up your combo multiplier. Coins will be magnetized and pulled towards your ship when you get close!
   * **Auto-Pause:** If you pull your hand out of camera view, the game will automatically pause after 1.5 seconds. Re-entering your hand resumes playing.
   * **Manual Controls:** Press **'P'** or **'SPACE'** to pause/resume. Press **'ESC'** to navigate back.
