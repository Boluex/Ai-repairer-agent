from flask import Flask, request, jsonify, send_file
import json
import uuid
from datetime import datetime, timedelta
import subprocess
import os

app = Flask(__name__)

# In-memory storage (use database later)
sessions = {}

# Path to your Rust executor
RUST_EXECUTOR = "../rust_executor/target/release/rust_executor"

@app.route('/generate-token', methods=['POST'])
def generate_token():
    email = request.json.get('email')
    duration = int(request.json.get('minutes', 30))  # Default 30 mins

    token = str(uuid.uuid4())[:8].upper()  # e.g., AI7X9K2M
    expires_at = datetime.now() + timedelta(minutes=duration)

    sessions[token] = {
        "email": email,
        "created_at": datetime.now().isoformat(),
        "expires_at": expires_at.isoformat(),
        "active": True,
        "plan": None,
        "logs": []
    }

    return jsonify({
        "token": token,
        "expires_in": duration,
        "expires_at": expires_at.isoformat()
    })

@app.route('/validate-token/<token>', methods=['GET'])
def validate_token(token):
    sess = sessions.get(token)
    if not sess:
        return jsonify({"valid": False, "error": "Invalid token"}), 404

    exp = datetime.fromisoformat(sess["expires_at"])
    if datetime.now() > exp:
        sess["active"] = False
        return jsonify({"valid": False, "error": "Session expired"}), 403

    return jsonify({
        "valid": True,
        "expires_at": sess["expires_at"],
        "active": sess["active"]
    })

@app.route('/get-plan', methods=['GET'])
def get_plan():
    token = request.args.get('token')
    sess = sessions.get(token)
    if sess and sess["active"] and sess["plan"]:
        return jsonify(sess["plan"])
    return jsonify({}), 204

@app.route('/submit-issue', methods=['POST'])
def submit_issue():
    token = request.json.get('token')
    software = request.json.get('software')
    issue = request.json.get('issue')
    ocr_text = request.json.get('ocr_text', "")

    if token not in sessions:
        return jsonify({"error": "Invalid session"}), 400

    # Run AI brain
    result = subprocess.run(
        ["python", "../ai_repair_brain.py", software, ocr_text or issue],
        text=True,
        capture_output=True
    )

    if result.returncode != 0:
        return jsonify({"error": "AI failed", "details": result.stderr}), 500

    # Load generated plan
    try:
        with open("../action_plan.json", "r") as f:
            plan = json.load(f)
        sessions[token]["plan"] = plan
        return jsonify({"status": "plan_generated", "plan": plan})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/log', methods=['POST'])
def receive_log():
    token = request.json.get('token')
    log_entry = request.json
    if token in sessions:
        sessions[token]["logs"].append(log_entry)
    return jsonify({"status": "logged"})

@app.route('/extend-session', methods=['POST'])
def extend_session():
    token = request.json.get('token')
    minutes = request.json.get('minutes', 15)
    if token not in sessions:
        return jsonify({"error": "Invalid session"}), 400

    exp = datetime.fromisoformat(sessions[token]["expires_at"])
    new_exp = exp + timedelta(minutes=minutes)
    sessions[token]["expires_at"] = new_exp.isoformat()
    return jsonify({"new_expires_at": new_exp.isoformat()})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
