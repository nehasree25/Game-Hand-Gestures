"""Setup and System Verification Utility.

Checks Python version, installs missing requirements, and verifies 
webcam availability and library imports.
"""

import sys
import subprocess
import time

def print_status(step: str, success: bool, msg: str = ""):
    icon = "[OK]" if success else "[FAIL]"
    padding = " " * (35 - len(step))
    print(f"{step}{padding}{icon} {msg}")

def check_python_version() -> bool:
    v = sys.version_info
    success = (v.major == 3 and v.minor >= 8)
    msg = f"Detected Python {v.major}.{v.minor}.{v.micro}"
    print_status("Checking Python version (>=3.8)", success, msg)
    return success

def check_libraries() -> bool:
    libraries = {
        "numpy": "numpy",
        "cv2": "opencv-python",
        "mediapipe": "mediapipe",
        "pygame": "pygame"
    }
    
    all_ok = True
    missing_packages = []
    
    for module, package in libraries.items():
        try:
            __import__(module)
            print_status(f"Import {module}", True)
        except ImportError:
            print_status(f"Import {module}", False, f"(Package: {package})")
            all_ok = False
            missing_packages.append(package)
            
    if not all_ok:
        print("\nMissing libraries detected. Attempting automatic installation...")
        try:
            cmd = [sys.executable, "-m", "pip", "install"] + missing_packages
            print(f"Running command: {' '.join(cmd)}")
            subprocess.check_call(cmd)
            print("\nLibraries installed successfully. Re-verifying imports...\n")
            
            # Re-verify
            all_ok = True
            for module in libraries:
                try:
                    __import__(module)
                    print_status(f"Re-import {module}", True)
                except ImportError:
                    print_status(f"Re-import {module}", False)
                    all_ok = False
        except Exception as e:
            print(f"Error executing pip installation: {e}")
            all_ok = False
            
    return all_ok

def check_camera() -> bool:
    try:
        import cv2
        print("Checking webcam access... (Opening camera index 0)")
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            ret, frame = cap.read()
            cap.release()
            if ret and frame is not None:
                print_status("Webcam test frame read", True, f"Frame size: {frame.shape[1]}x{frame.shape[0]}")
                return True
            else:
                print_status("Webcam test frame read", False, "Could not capture frame from camera")
                return False
        else:
            print_status("Webcam access", False, "Could not open camera index 0")
            return False
    except Exception as e:
        print_status("Webcam access", False, f"Error: {e}")
        return False

def main():
    print("=" * 60)
    print(" FINGER TRACKING GAME - PRE-FLIGHT VALIDATION CHECK ")
    print("=" * 60)
    
    py_ok = check_python_version()
    lib_ok = check_libraries()
    cam_ok = check_camera()
    
    print("=" * 60)
    print(" SUMMARY ")
    print("=" * 60)
    
    if py_ok and lib_ok:
        print("All software dependencies are correct and verified!")
        if not cam_ok:
            print("\n[WARNING] Webcam was not found or could not be accessed.")
            print("The game will run in MOUSE CONTROL mode fallback by default.")
            print("To use Hand-Tracking, connect a camera and check privacy settings.")
        else:
            print("\nWebcam detected successfully! Hand-Tracking mode ready.")
        
        print("\nTo start the game, run:")
        print(">>> python main.py")
    else:
        print("[ERROR] Verification failed. Please resolve software requirements.")
        print("Ensure you have virtual environments or packages matching requirements.txt.")
    print("=" * 60)

if __name__ == "__main__":
    main()
