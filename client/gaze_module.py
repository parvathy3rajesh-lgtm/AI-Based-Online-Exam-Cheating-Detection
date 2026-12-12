import time

# -------- LANDMARK INDEXES --------
LEFT_EYE = [
    33, 7, 163, 144, 145, 153, 154, 155,
    133, 173, 157, 158, 159, 160, 161, 246
]

LEFT_IRIS = [468, 469, 470, 471]

# -------- PARAMETERS --------
CALIBRATION_TIME = 3.0
GAZE_TIME_THRESHOLD = 2.0
TOLERANCE = 0.08

# -------- STATE VARIABLES --------
calibration_start = None
center_samples = []
calibrated_center = None

gaze_away_start = None
violation_count = 0


def eye_bounds(lm, ids, w, h):
    xs = [lm[i].x * w for i in ids]
    ys = [lm[i].y * h for i in ids]
    return min(xs), max(xs), min(ys), max(ys)


def iris_center(lm, ids, w, h):
    xs = [lm[i].x * w for i in ids]
    ys = [lm[i].y * h for i in ids]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def detect_gaze(frame, face_landmarks):
    global calibration_start, calibrated_center
    global gaze_away_start, violation_count

    h, w, _ = frame.shape
    now = time.time()

    if not face_landmarks:
        return None

    lm = face_landmarks.landmark

    left, right, top, bottom = eye_bounds(lm, LEFT_EYE, w, h)
    if (right - left) == 0 or (bottom - top) == 0:
        return None

    iris_x, iris_y = iris_center(lm, LEFT_IRIS, w, h)

    x_ratio = (iris_x - left) / (right - left)
    y_ratio = (iris_y - top) / (bottom - top)

    # -------- CALIBRATION --------
    if calibrated_center is None:
        if calibration_start is None:
            calibration_start = now
            center_samples.clear()

        center_samples.append((x_ratio, y_ratio))

        if now - calibration_start >= CALIBRATION_TIME:
            avg_x = sum(x for x, y in center_samples) / len(center_samples)
            avg_y = sum(y for x, y in center_samples) / len(center_samples)
            calibrated_center = (avg_x, avg_y)

        return None

    cx, cy = calibrated_center

    # -------- CENTER CHECK --------
    if abs(x_ratio - cx) <= TOLERANCE and abs(y_ratio - cy) <= TOLERANCE:
        gaze_away_start = None
        return None

    # -------- GAZE AWAY TIMER --------
    if gaze_away_start is None:
        gaze_away_start = now
        return None

    duration = now - gaze_away_start

    if duration >= GAZE_TIME_THRESHOLD:
        violation_count += 1
        gaze_away_start = None

        if violation_count == 1:
            return "INFO: Gaze away from screen"
        elif violation_count == 2:
            return "WARNING: Repeated gaze away"
        else:
            return "CHEATING: Continuous gaze away"

    return None