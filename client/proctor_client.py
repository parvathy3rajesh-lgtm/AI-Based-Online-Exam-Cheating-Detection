import cv2
import mediapipe as mp
import requests

from client.face_module import detect_faces
from client.gaze_module import detect_gaze

# ---------------- CONFIG ----------------
SERVER_URL = "http://127.0.0.1:5000/log_violation"
STUDENT_ID = "student_demo"

# ---------------- MEDIAPIPE INIT ----------------
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(
    max_num_faces=2,  # changed from 5
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

# ---------------- SEND TO SERVER ----------------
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
        print(f"[SERVER LOGGED] {vtype} -> {reason}")
    except Exception as e:
        print("Server connection error:", e)


# ---------------- MAIN LOOP ----------------
cap = cv2.VideoCapture(0)

print("Proctoring Started. Press ESC to exit.")

while True:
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
        # Let face_module manage no-face detection
        face_status = detect_faces(frame)

    # -------- HANDLE VIOLATIONS --------
    if face_status:
        send_violation("face", face_status)

    if gaze_status:
        send_violation("gaze", gaze_status)

    cv2.imshow("Unified Proctoring System", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()