import os
import queue
import sounddevice as sd
import vosk
import json
import threading
from flask import Flask, render_template, request, jsonify
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# ----------------------------
# CONFIG
# ----------------------------
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

genai.configure(api_key=os.environ["GOOGLE_API_KEY"])
model_gem = genai.GenerativeModel("gemini-1.5-flash")

vosk_model_path = r"D:\Project-Isaii\test\vosk-model-small-en-us-0.15"
if not os.path.exists(vosk_model_path):
    raise FileNotFoundError(f"Vosk model not found at {vosk_model_path}")

stt_model = vosk.Model(vosk_model_path)

q = queue.Queue()
listening = False
transcribed_text = ""

# ----------------------------
# AUDIO CALLBACK
# ----------------------------
def callback(indata, frames, time, status):
    if listening:
        q.put(bytes(indata))

def listen_in_background():
    global transcribed_text
    rec = vosk.KaldiRecognizer(stt_model, 16000)
    while listening:
        data = q.get()
        if rec.AcceptWaveform(data):
            result = json.loads(rec.Result())
            if "text" in result:
                transcribed_text += " " + result["text"]

# ----------------------------
# FLASK APP
# ----------------------------
app = Flask(__name__)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/start-listening", methods=["POST"])
def start_listening():
    global listening, transcribed_text
    transcribed_text = ""
    listening = True
    threading.Thread(target=listen_in_background, daemon=True).start()
    sd.InputStream(callback=callback, channels=1, samplerate=16000).start()
    return jsonify({"status": "listening"})

@app.route("/stop-listening", methods=["POST"])
def stop_listening():
    global listening
    listening = False
    return jsonify({"status": "stopped", "text": transcribed_text.strip()})

@app.route("/ask", methods=["POST"])
def ask():
    user_input = request.json.get("message", "")
    if not user_input:
        return jsonify({"reply": "Please say or type something."})
    
    prompt = f"You are a professional interviewer. Continue the interview professionally.\nUser: {user_input}"
    response = model_gem.generate_content(prompt)
    return jsonify({"reply": response.text})

@app.route("/start-interview", methods=["GET"])
def start_interview():
    intro_prompt = (
        "You are a professional interviewer for a job position. "
        "Start the interview by greeting the candidate and asking the first question."
    )
    response = model_gem.generate_content(intro_prompt)
    return jsonify({"reply": response.text})

# ----------------------------
# MAIN
# ----------------------------
if __name__ == "__main__":
    app.run(debug=True)
