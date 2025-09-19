#!/usr/bin/env python3
"""
AI Repair Brain - Uses DuckDuckGo + Ollama to generate repair plans
Reads OCR text from current_error.txt if available
"""

import json
import os
import subprocess
import sys
from datetime import datetime
from typing import List, Dict
import requests
from ddgs import DDGS
import time

CONFIG_FILE = "config.json"

def load_config():
    try:
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ Config error: {e}")
        return {}

def search_duckduckgo(query: str, max_results: int = 20) -> List[Dict]:
    results = []
    for attempt in range(3):
        try:
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_results):
                    results.append({
                        "title": r.get("title", ""),
                        "body": r.get("body", ""),
                        "url": r.get("href", "")
                    })
            print(f"✅ Found {len(results)} results")
            return results
        except Exception as e:
            print(f"❌ Attempt {attempt + 1} failed: {e}")
            time.sleep(2)
    print("⚠️ Search failed. Proceeding with AI knowledge only.")
    return []

def call_ollama(prompt: str, model: str = "qwen3:4b") -> str:
    try:
        result = subprocess.run(
            ["ollama", "run", model],
            input=prompt,
            text=True,
            capture_output=True,
            timeout=300
        )
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return f"Error: {result.stderr}"
    except Exception as e:
        return f"❌ Failed to run Ollama: {e}"

def create_ai_prompt(software: str, issue: str, results: List[Dict], file_location: str = None) -> str:
    context = "\n\n".join([
        f"Title: {r['title']}\nSnippet: {r['body']}\nURL: {r['url']}"
        for r in results[:3]
    ])

    file_info = f"\nInstaller Path: {file_location}" if file_location else ""

    return f"""You are an expert Linux/Windows software repair assistant.

User Issue:
Software: {software}
Problem: {issue}{file_info}

I found these online solutions:
{context}

Based on this, explain the likely cause and provide 2-3 progressive fixes (simple to advanced).

Then output a JSON action plan in this EXACT format:

{{
  "software": "{software}",
  "issue": "{issue}",
  "attempts": [
    {{
      "id": 1,
      "description": "Clear cache",
      "actions": [
        {{"action_type": "delete_folder", "value": "/home/user/.cache/broken_app"}},
        {{"action_type": "command", "value": "sudo apt reinstall {software}"}}
      ]
    }}
  ]
}}

Available actions:
- command: Run shell command
- run: Execute program
- delete_folder: Remove directory
- delete_file: Remove file
- download: Download file from URL"""

def parse_ai_output(ai_output: str) -> tuple[str, dict]:
    try:
        start = ai_output.find('{')
        end = ai_output.rfind('}') + 1
        if start == -1 or end == 0:
            return ai_output, {"error": "No JSON found"}
        notes = ai_output[:start].strip()
        plan = json.loads(ai_output[start:end])
        return notes, plan
    except Exception as e:
        return ai_output, {"error": str(e)}

def save_outputs(notes: str, plan: dict, software: str, issue: str, config: dict):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(config["notes_file"], "w", encoding="utf-8") as f:
        f.write(f"""=====================================
AI Tech Repairer - Repair Guide
=====================================
{timestamp}

📦 Software: {software}
⚠️  Issue: {issue}

📝 Repair Notes:
{notes}

💡 Follow the steps above, or click 'Fix It!' to run automatically.
""")

    with open(config["plan_file"], "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2)

    log_dir = config["logs_dir"]
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, f"repair_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(log_path, "w") as f:
        json.dump({"software": software, "issue": issue, "plan": plan}, f, indent=2)

    print(f"✅ Generated: {config['notes_file']} and {config['plan_file']}")

def main():
    config = load_config()
    if not config:
        return

    if len(sys.argv) > 1:
        software = sys.argv[1]
        issue_input = sys.argv[2] if len(sys.argv) > 2 else ""
    else:
        software = input("🔧 Software: ").strip()
        issue_input = input("❗ Issue: ").strip()

    if not software:
        print("❌ Missing software name")
        return

    # Use OCR if available
    ocr_issue = ""
    if os.path.exists("current_error.txt"):
        with open("current_error.txt", "r") as f:
            ocr_issue = f.read().strip()
        print(f"🖼️ OCR Detected: {ocr_issue}")
        os.remove("current_error.txt")  # Delete after use

    issue = ocr_issue or issue_input or "unknown issue"

    query = f"{software} {issue} site:askubuntu.com OR site:stackoverflow.com"
    results = search_duckduckgo(query)
    if not results:
        results = [{"title": "Generic Fix", "body": "Try reinstalling", "url": "fallback"}]

    prompt = create_ai_prompt(software, issue, results)
    ai_response = call_ollama(prompt, config["ollama_model"])

    notes, plan = parse_ai_output(ai_response)
    save_outputs(notes, plan, software, issue, config)

    print("\n🎉 Repair plan generated!")
    print(f"📄 View guide: {config['notes_file']}")
    print(f"⚡ Run: python repair_gui.py")

if __name__ == "__main__":
    main()