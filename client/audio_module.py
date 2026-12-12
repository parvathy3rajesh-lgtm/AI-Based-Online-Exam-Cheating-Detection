import sounddevice as sd
import numpy as np
import whisper
import requests
import tempfile
import time
import scipy.io.wavfile as wav
import os
os.environ["PATH"] += os.pathsep + r"C:\ffmpeg\bin"

SERVER_URL = "http://127.0.0.1:5000/log_violation"

# Load Whisper model once
model = whisper.load_model("base")

# ---------------------------
# SEND VIOLATION TO SERVER
# ---------------------------
def send_violation(student_id, speech):

    try:
        requests.post(
            SERVER_URL,
            json={
                "student_id": student_id,
                "type": "audio",
                "reason": f"Suspicious speech detected"
            }
        )
    except:
        pass


# ---------------------------
# ASK OLLAMA TO ANALYZE TEXT
# ---------------------------
def analyze_with_ollama(text):

    prompt = f"""
You are an AI exam proctor.

Analyze the following speech from a student during an exam.

If the speech indicates cheating, asking someone for help,
or using a phone/assistant, respond ONLY with: CHEATING.

If it is harmless like coughing or random talking,
respond ONLY with: NORMAL.

Speech: "{text}"
"""

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "gemma:2b",
                "prompt": prompt,
                "stream": False
            }
        )

        result = response.json()["response"]

        return result.strip()

    except:
        return "NORMAL"


# ---------------------------
# AUDIO DETECTION LOOP
# ---------------------------
def detect_audio(student_id):

    samplerate = 16000
    duration = 1

    print("Audio monitoring started")

    while True:

        recording = sd.rec(
        int(duration * samplerate),
        samplerate=samplerate,
        channels=1,
        device=2
)

        sd.wait()

        audio = np.squeeze(recording)

        volume = np.linalg.norm(audio)
        print("Volume:", volume)
        # Ignore silence
        if volume < 0.00001:
            continue

        # Save temporary audio
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:

            wav.write(f.name, samplerate, audio)

            # Speech → Text
            result = model.transcribe(f.name)

            text = result["text"].strip()

            if text == "":
                continue

            print("Suspicious audio detected")

            # Send to Ollama
            decision = analyze_with_ollama(text)

            print("Ollama decision:", decision)

            if "CHEATING" in decision.upper():

                print("CHEATING DETECTED FROM AUDIO")

                send_violation(student_id, text)

        time.sleep(0.3)