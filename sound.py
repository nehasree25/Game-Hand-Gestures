"""Programmatic Sound Synthesizer for Retro Game Effects.

Synthesizes sound effects using NumPy and Pygame mixer to avoid loading external assets.
Includes a graceful fallback if the sound card is missing or disabled.
"""

import math
import numpy as np
import pygame

class SoundSynthesizer:
    """Synthesizes and plays game audio effects using NumPy and Pygame's mixer."""
    
    def __init__(self, sample_rate: int = 22050):
        self.sample_rate = sample_rate
        self.enabled = False
        
        # Check if Pygame mixer is initialized
        if not pygame.mixer.get_init():
            try:
                pygame.mixer.init(frequency=self.sample_rate, size=-16, channels=1)
                self.enabled = True
            except Exception as e:
                print(f"Warning: Failed to initialize Pygame mixer: {e}. Running in silent mode.")
                self.enabled = False
        else:
            self.enabled = True

        # Pre-synthesize sound effects if enabled
        if self.enabled:
            self.sound_coin = self._create_coin_sound()
            self.sound_hit = self._create_hit_sound()
            self.sound_pause = self._create_pause_sound()
            self.sound_game_over = self._create_game_over_sound()
            self.sound_level_up = self._create_level_up_sound()
            self.sound_hover = self._create_hover_sound()
        else:
            self.sound_coin = None
            self.sound_hit = None
            self.sound_pause = None
            self.sound_game_over = None
            self.sound_level_up = None
            self.sound_hover = None

    def _generate_wave(self, type_name: str, t: np.ndarray, theta: np.ndarray) -> np.ndarray:
        """Helper to generate specific waveform values."""
        if type_name == "sine":
            return np.sin(theta)
        elif type_name == "square":
            return np.sign(np.sin(theta))
        elif type_name == "sawtooth":
            return 2.0 * (t * (theta / (2.0 * np.pi)) % 1.0) - 1.0
        elif type_name == "triangle":
            return 2.0 * np.abs(2.0 * (theta / (2.0 * np.pi) % 1.0) - 1.0) - 1.0
        elif type_name == "noise":
            return np.random.uniform(-1.0, 1.0, len(t))
        return np.sin(theta)

    def _synthesize_sweep(
        self, 
        f_start: float, 
        f_end: float, 
        duration: float, 
        volume: float = 0.1, 
        wave_type: str = "sine",
        envelope_fade_out: bool = True
    ) -> pygame.mixer.Sound:
        """Generate a sound sweep from f_start to f_end over duration."""
        num_samples = int(duration * self.sample_rate)
        t = np.linspace(0, duration, num_samples, endpoint=False)
        
        # Calculate instantaneous phase for linear frequency modulation:
        # f(t) = f_start + (f_end - f_start) * t / duration
        # theta(t) = 2 * pi * \int f(t) dt = 2 * pi * (f_start * t + 0.5 * (f_end - f_start)/duration * t^2)
        theta = 2.0 * np.pi * (f_start * t + 0.5 * (f_end - f_start) / duration * t * t)
        
        # Generate waveform
        samples = self._generate_wave(wave_type, t, theta)
        
        # Apply amplitude envelope (fade out to avoid pops)
        envelope = np.ones(num_samples)
        if envelope_fade_out:
            # Linear decay
            envelope = np.linspace(1.0, 0.0, num_samples)
        
        # Smooth fade-in (first 5% of samples)
        fade_in_samples = int(num_samples * 0.05)
        if fade_in_samples > 0:
            envelope[:fade_in_samples] *= np.linspace(0.0, 1.0, fade_in_samples)
            
        samples *= envelope
        
        # Scale to 16-bit integer range
        audio_data = (samples * volume * 32767).astype(np.int16)
        
        # Return Sound object
        try:
            return pygame.sndarray.make_sound(audio_data)
        except Exception as e:
            print(f"Error creating sound buffer: {e}")
            return None

    def _create_coin_sound(self) -> pygame.mixer.Sound:
        """Create a clean 8-bit style coin chime."""
        # A quick dual pitch sound: 950Hz for 0.07s, then 1300Hz for 0.15s
        sr = self.sample_rate
        d1, d2 = 0.06, 0.14
        v = 0.08
        
        t1 = np.linspace(0, d1, int(d1 * sr), endpoint=False)
        t2 = np.linspace(0, d2, int(d2 * sr), endpoint=False)
        
        # Pure sine tone
        s1 = np.sin(2 * np.pi * 987.77 * t1)  # B5
        s2 = np.sin(2 * np.pi * 1318.51 * t2) # E6
        
        # Fade out s2
        s2 *= np.linspace(1.0, 0.0, len(t2))
        
        samples = np.concatenate([s1, s2])
        audio_data = (samples * v * 32767).astype(np.int16)
        try:
            return pygame.sndarray.make_sound(audio_data)
        except:
            return self._synthesize_sweep(987.77, 1318.51, 0.2, volume=v)

    def _create_hit_sound(self) -> pygame.mixer.Sound:
        """Create a heavy noise explosion sound on collision."""
        sr = self.sample_rate
        duration = 0.35
        num_samples = int(duration * sr)
        
        t = np.linspace(0, duration, num_samples, endpoint=False)
        
        # Blend low frequency square sweep and white noise
        freq_sweep = 2.0 * np.pi * (160 * t + 0.5 * (50 - 160) / duration * t * t)
        sine_part = np.sign(np.sin(freq_sweep)) # square wave
        noise_part = np.random.uniform(-1.0, 1.0, num_samples)
        
        samples = 0.4 * sine_part + 0.6 * noise_part
        
        # Exponential volume decay
        envelope = np.exp(-6.0 * t)
        samples *= envelope
        
        audio_data = (samples * 0.15 * 32767).astype(np.int16)
        try:
            return pygame.sndarray.make_sound(audio_data)
        except:
            return None

    def _create_pause_sound(self) -> pygame.mixer.Sound:
        """Create two quick blips for pause/resume."""
        sr = self.sample_rate
        duration = 0.12
        num_samples = int(duration * sr)
        t = np.linspace(0, duration, num_samples, endpoint=False)
        
        # Sine wave jumping from E5 to C5
        split = num_samples // 2
        theta = np.zeros(num_samples)
        theta[:split] = 2 * np.pi * 659.25 * t[:split]
        theta[split:] = 2 * np.pi * 523.25 * t[split:]
        
        samples = np.sin(theta)
        # Apply volume envelopes
        samples[:split] *= np.linspace(1.0, 0.2, split)
        samples[split:] *= np.linspace(1.0, 0.0, num_samples - split)
        
        audio_data = (samples * 0.08 * 32767).astype(np.int16)
        try:
            return pygame.sndarray.make_sound(audio_data)
        except:
            return None

    def _create_game_over_sound(self) -> pygame.mixer.Sound:
        """Create a melancholy arpeggio sweep for game over."""
        sr = self.sample_rate
        notes = [392.00, 349.23, 311.13, 261.63] # G4, F4, Eb4, C4
        note_dur = 0.15
        
        samples_list = []
        for note in notes:
            t = np.linspace(0, note_dur, int(note_dur * sr), endpoint=False)
            s = np.sin(2 * np.pi * note * t)
            # Add some triangle shape to make it woodwind-like
            s_tri = 2.0 * np.abs(2.0 * (note * t % 1.0) - 1.0) - 1.0
            s = 0.7 * s + 0.3 * s_tri
            s *= np.linspace(1.0, 0.3, len(t))
            samples_list.append(s)
            
        # Final long fading chord
        t_chord = np.linspace(0, 0.5, int(0.5 * sr), endpoint=False)
        chord = (np.sin(2 * np.pi * 196.00 * t_chord) + 
                 np.sin(2 * np.pi * 233.08 * t_chord) + 
                 np.sin(2 * np.pi * 261.63 * t_chord)) / 3.0
        chord *= np.linspace(1.0, 0.0, len(t_chord))
        samples_list.append(chord)
        
        samples = np.concatenate(samples_list)
        audio_data = (samples * 0.1 * 32767).astype(np.int16)
        try:
            return pygame.sndarray.make_sound(audio_data)
        except:
            return None

    def _create_level_up_sound(self) -> pygame.mixer.Sound:
        """Create an upbeat ascending scale chord."""
        # Quick sweep from C5 to C6
        return self._synthesize_sweep(523.25, 1046.50, 0.3, volume=0.08, wave_type="sine")

    def _create_hover_sound(self) -> pygame.mixer.Sound:
        """Create a tiny, quick clicking sound for menu hover."""
        return self._synthesize_sweep(440, 600, 0.03, volume=0.05, wave_type="sine")

    def play_coin(self):
        """Play coin pickup sound."""
        if self.enabled and self.sound_coin:
            self.sound_coin.play()

    def play_hit(self):
        """Play hit collision sound."""
        if self.enabled and self.sound_hit:
            self.sound_hit.play()

    def play_pause(self):
        """Play pause sound."""
        if self.enabled and self.sound_pause:
            self.sound_pause.play()

    def play_game_over(self):
        """Play game over sound."""
        if self.enabled and self.sound_game_over:
            self.sound_game_over.play()

    def play_level_up(self):
        """Play level up sound."""
        if self.enabled and self.sound_level_up:
            self.sound_level_up.play()

    def play_hover(self):
        """Play menu hover click sound."""
        if self.enabled and self.sound_hover:
            self.sound_hover.play()
