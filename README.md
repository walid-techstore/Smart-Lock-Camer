# Smart-Lock-Camer

A Windows 10/11 webcam face-monitoring prototype.

## Current prototype
- Enrolls one owner face using the webcam.
- Recognizes the enrolled face while the app is running.
- Locks Windows after the owner has not been recognized for 30 seconds.
- An unknown face does not count as the owner, so another person in view does not reset the absence timer.

## Important limitation
This prototype does **not** unlock Windows from the sign-in/lock screen. Secure face sign-in requires a Windows Credential Provider or Windows Hello integration; a normal Python webcam app cannot safely replace Windows authentication. That feature is not implemented yet.

## Requirements
- Windows 10 or 11
- Python 3.10 or newer
- A working webcam

## Run
1. Install Python and enable adding Python to PATH.
2. Double-click `run.bat`.
3. On first launch, look at the camera and press **E** to enroll. Keep your face visible until 40 samples are collected.
4. The app then monitors the camera. Press **Q** in its camera window to stop.

The launcher creates a local virtual environment and installs dependencies automatically.

## Configuration
Edit these values near the top of `app.py`:
- `ABSENCE_SECONDS = 30`: delay before locking.
- `CONFIDENCE_LIMIT = 65`: recognition threshold; it must be tested with your lighting and camera.
- `CAMERA_INDEX = 0`: webcam index.

## Privacy
Face samples and the trained model are stored locally in the `faces` folder and `face_model.yml`. This app does not upload them. Delete those local files to remove enrolled face data.

## Safety
Test while you can easily regain access to your Windows account. Keep your Windows password/PIN available. This is a prototype, not a certified biometric security product.
