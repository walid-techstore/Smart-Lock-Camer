import os
import time
import ctypes
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT, "faces")
MODEL_PATH = os.path.join(ROOT, "face_model.yml")
ABSENCE_SECONDS = 30
CONFIDENCE_LIMIT = 65  # Lower is a closer match; adjust after real-world testing.
CAMERA_INDEX = 0
SAMPLE_COUNT = 40

os.makedirs(DATA_DIR, exist_ok=True)


def face_detector():
    path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    detector = cv2.CascadeClassifier(path)
    if detector.empty():
        raise RuntimeError("Could not load OpenCV face detector.")
    return detector


def capture_face_samples(camera, detector):
    print("\nFace setup: look at the camera and press E to start collecting samples.")
    print("Press Q to cancel. Keep your face in view and move slightly.")
    samples = []
    collecting = False
    frame_number = 0

    while len(samples) < SAMPLE_COUNT:
        ok, frame = camera.read()
        if not ok:
            print("Camera read failed.")
            return False
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = detector.detectMultiScale(gray, 1.2, 5, minSize=(90, 90))
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 220, 0), 2)
            if collecting and frame_number % 3 == 0:
                crop = gray[y:y + h, x:x + w]
                crop = cv2.resize(crop, (200, 200))
                samples.append(crop)
                cv2.imwrite(os.path.join(DATA_DIR, f"face_{len(samples):03d}.png"), crop)
        frame_number += 1
        status = f"Samples: {len(samples)}/{SAMPLE_COUNT} | E: start | Q: quit"
        cv2.putText(frame, status, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.imshow("Smart Lock - Face setup", frame)
        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), ord("Q")):
            return False
        if key in (ord("e"), ord("E")):
            collecting = True
        if collecting and not len(faces):
            print("Keep your face visible in the camera.")
    cv2.destroyWindow("Smart Lock - Face setup")
    return train_model(samples)


def train_model(samples=None):
    if samples is None:
        samples = []
        for name in sorted(os.listdir(DATA_DIR)):
            if name.lower().endswith((".png", ".jpg", ".jpeg")):
                image = cv2.imread(os.path.join(DATA_DIR, name), cv2.IMREAD_GRAYSCALE)
                if image is not None:
                    samples.append(cv2.resize(image, (200, 200)))
    if len(samples) < 10:
        return False
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(samples, np.zeros(len(samples), dtype=np.int32))
    recognizer.write(MODEL_PATH)
    return True


def lock_windows():
    print("Owner absent. Locking Windows.")
    ctypes.windll.user32.LockWorkStation()


def main():
    detector = face_detector()
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    if os.path.exists(MODEL_PATH):
        recognizer.read(MODEL_PATH)
    else:
        print("No enrolled face found. Starting face setup.")
        camera = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
        if not camera.isOpened():
            raise RuntimeError("Cannot open webcam. Check camera permissions.")
        try:
            if not capture_face_samples(camera, detector):
                print("Face setup was not completed.")
                return
            recognizer.read(MODEL_PATH)
        finally:
            camera.release()
            cv2.destroyAllWindows()

    camera = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
    if not camera.isOpened():
        raise RuntimeError("Cannot open webcam. Check camera permissions.")

    print("Smart Lock is running. Press Q in the camera window to stop.")
    print(f"Windows will lock after {ABSENCE_SECONDS} seconds without your recognized face.")
    last_owner_seen = time.monotonic()
    locked = False

    try:
        while True:
            ok, frame = camera.read()
            if not ok:
                time.sleep(0.5)
                continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = detector.detectMultiScale(gray, 1.2, 5, minSize=(90, 90))
            owner_seen = False

            for (x, y, w, h) in faces:
                crop = cv2.resize(gray[y:y + h, x:x + w], (200, 200))
                label, confidence = recognizer.predict(crop)
                is_owner = label == 0 and confidence <= CONFIDENCE_LIMIT
                if is_owner:
                    owner_seen = True
                color = (0, 200, 0) if is_owner else (0, 165, 255)
                name = "YOU" if is_owner else "Unknown"
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                cv2.putText(frame, f"{name} ({confidence:.0f})", (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

            if owner_seen:
                last_owner_seen = time.monotonic()
                locked = False
            remaining = max(0, ABSENCE_SECONDS - int(time.monotonic() - last_owner_seen))
            cv2.putText(frame, f"Lock countdown: {remaining}s", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.imshow("Smart Lock - Monitoring", frame)

            if not locked and time.monotonic() - last_owner_seen >= ABSENCE_SECONDS:
                locked = True
                lock_windows()
                # Keep monitoring after unlock; the owner must be recognized again.
            if cv2.waitKey(1) & 0xFF in (ord("q"), ord("Q")):
                break
    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
