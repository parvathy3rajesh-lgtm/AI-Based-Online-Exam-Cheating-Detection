import cv2
import mediapipe as mp
import requests
import threading

from .face_module import detect_faces
from .gaze_module import detect_gaze
from .audio_module import detect_audio

SERVER_URL = "http://127.0.0.1:5000/log_violation"
STUDENT_ID = None

running = False


def send_violation(vtype, reason):
    try:
        requests.post(
            SERVER_URL,
            json={
                "student_id": STUDENT_ID,
                "type": vtype,
                "reason": reason
            }
        )
    except:
        pass


def proctoring_loop():
    global running

    cap = cv2.VideoCapture(0)

    mp_face_mesh = mp.solutions.face_mesh
    face_mesh = mp_face_mesh.FaceMesh(
        max_num_faces=2,   # changed from 5
        refine_landmarks=True
    )

    while running:
        ret, frame = cap.read()
        if not ret:
            break

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = face_mesh.process(rgb)

        face_status = None
        gaze_status = None

        # -------- FACE + GAZE DETECTION --------
        if result.multi_face_landmarks:
            face_status = detect_faces(frame)
            gaze_status = detect_gaze(frame, result.multi_face_landmarks[0])
        else:
            # Let face_module handle no-face detection logic
            face_status = detect_faces(frame)

        # -------- HANDLE VIOLATIONS --------
        if face_status:
            send_violation("face", face_status)

        if gaze_status:
            send_violation("gaze", gaze_status)

    cap.release()
    cv2.destroyAllWindows()


def start_proctoring(student_id):

    global running, STUDENT_ID

    STUDENT_ID = student_id
    running = True

    # video monitoring
    threading.Thread(target=proctoring_loop, daemon=True).start()

    # audio monitoring
    threading.Thread(target=detect_audio, args=(student_id,), daemon=True).start()


def stop_proctoring():
    global running
    running = False