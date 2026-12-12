import cv2
import mediapipe as mp
import time

mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(
    max_num_faces=5,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

# -------- STATE VARIABLES --------
main_face_assigned = False
other_face_present = False
event_count = 0

# new variables
last_no_face_violation = 0
no_face_start = None


def detect_faces(frame):

    global main_face_assigned, other_face_present
    global event_count, last_no_face_violation, no_face_start

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = face_mesh.process(rgb)

    # -------- NO FACE DETECTED --------
    if not result.multi_face_landmarks:

        if no_face_start is None:
            no_face_start = time.time()

        elapsed = time.time() - no_face_start

        # Only trigger after 2 seconds
        if elapsed > 2:

            # Cooldown: log once every 3 seconds
            if time.time() - last_no_face_violation > 2:
                last_no_face_violation = time.time()
                return "CHEATING: No face detected"

        return None

    # reset timer if face comes back
    no_face_start = None

    face_count = len(result.multi_face_landmarks)

    # Assign main face
    if face_count == 1 and not main_face_assigned:
        main_face_assigned = True
        return None

    # Multiple faces
    if face_count > 1 and not other_face_present:

        other_face_present = True
        event_count += 1

        if event_count == 1:
            return "INFO: Another face detected"

        elif event_count == 2:
            return "WARNING: Another face detected again"

        else:
            return "CHEATING: Multiple face violations"

    if face_count <= 1:
        other_face_present = False

    return None