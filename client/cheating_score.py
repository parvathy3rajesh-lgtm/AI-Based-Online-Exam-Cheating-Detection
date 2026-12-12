import pandas as pd

def calculate_cheating_score():

    # GAZE
    eye_log = pd.read_csv("data/eye_gaze_cheating_log.csv")
    gaze_count = len(eye_log)

    # VIOLATIONS
    violation_log = pd.read_csv("violation_log.csv")
    audio_violations = len(violation_log[violation_log["type"] == "audio"])

    tab_switch_count = len(violation_log[violation_log["type"] == "tab_switch"])
    face_missing_count = len(violation_log[violation_log["type"] == "face_missing"])
    multiple_face_count = len(violation_log[violation_log["type"] == "multiple_faces"])

    face_total = face_missing_count + multiple_face_count

    # WEIGHTS
    gaze_weight = 4
    tab_weight = 5
    face_weight = 7
    audio_weight = 6

    score = (
        gaze_count * gaze_weight +
        tab_switch_count * tab_weight +
        face_total * face_weight +
        audio_violations * audio_weight
    )
    max_score = 100
    percentage = (score / max_score) * 100

    if percentage >= 50:
        risk = "HIGH"
    elif percentage >= 25:
        risk = "MEDIUM"
    else:
        risk = "LOW"

    return {
        "percentage": round(percentage, 2),
        "gaze_violations": gaze_count,
        "tab_switch_violations": tab_switch_count,
        "face_violations": face_total,
        "audio_violations": audio_violations,  # <-- ADD THIS LINE
        "risk_level": risk
    }