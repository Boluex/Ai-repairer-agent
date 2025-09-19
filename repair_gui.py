#!/usr/bin/env python3
"""
AI Tech Repairer - Graphical User Interface
Allows user to upload existing screenshot for OCR
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import subprocess
import json
import os
import threading
import time
import platform

CONFIG_FILE = "config.json"

def load_config():
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r') as f:
                config = json.load(f)
        else:
            config = {
                "ai_backend": "ollama",
                "ollama_model": "qwen3:4b",
                "notes_file": "notes.txt",
                "plan_file": "action_plan.json",
                "logs_dir": "logs",
                "knowledge_base_dir": "knowledge_base"
            }
            detected_os = platform.system().lower()
            if detected_os == "linux":
                config["os_type"] = "linux"
                config["rust_executor_path"] = "./rust_executor/target/release/rust_executor"
            elif detected_os == "windows":
                config["os_type"] = "windows"
                config["rust_executor_path"] = ".\\rust_executor\\target\\release\\rust_executor.exe"
            else:
                config["os_type"] = "unknown"
        os.makedirs(config["logs_dir"], exist_ok=True)
        os.makedirs(config["knowledge_base_dir"], exist_ok=True)
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2)
        return config
    except Exception as e:
        messagebox.showerror("Config Error", f"Could not load/create config: {e}")
        return {}

class RepairGUI:
    def __init__(self, root):
        self.root = root
        self.config = load_config()
        self.setup_ui()

    def setup_ui(self):
        self.root.title("🤖 AI Tech Repairer")
        self.root.geometry("800x700")
        self.root.resizable(True, True)

        header = tk.Label(self.root, text="AI Tech Repairer", font=("Helvetica", 18, "bold"))
        header.pack(pady=10)

        subheader = tk.Label(self.root, text="Describe your software issue or upload an error screenshot", font=("Helvetica", 10))
        subheader.pack(pady=5)

        input_frame = ttk.LabelFrame(self.root, text="Your Issue", padding=10)
        input_frame.pack(fill=tk.X, padx=20, pady=10)

        ttk.Label(input_frame, text="Software Name:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.software_entry = ttk.Entry(input_frame, width=50)
        self.software_entry.grid(row=0, column=1, padx=10, pady=5)

        ttk.Label(input_frame, text="Issue Description:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.issue_entry = ttk.Entry(input_frame, width=50)
        self.issue_entry.grid(row=1, column=1, padx=10, pady=5)

        # 🔧 Fix: Added installer path field and self.file_entry
        ttk.Label(input_frame, text="Installer Path (optional):").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.file_entry = ttk.Entry(input_frame, width=50)
        self.file_entry.grid(row=2, column=1, padx=10, pady=5)

        btn_frame = ttk.Frame(input_frame)
        btn_frame.grid(row=2, column=2, pady=10, sticky=tk.W)

        ttk.Button(btn_frame, text="📁 Select Installer", command=self.browse_installer).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="🖼️ Upload Error Screenshot", command=self.upload_screenshot).pack(side=tk.LEFT, padx=2)

        main_btn_frame = tk.Frame(self.root)
        main_btn_frame.pack(pady=10)

        ttk.Button(main_btn_frame, text="🔍 Analyze Issue", command=self.start_analysis).pack(side=tk.LEFT, padx=5)
        ttk.Button(main_btn_frame, text="🚀 Fix It!", command=self.run_repair).pack(side=tk.LEFT, padx=5)
        ttk.Button(main_btn_frame, text="🗑️ Clear All", command=self.clear_all).pack(side=tk.LEFT, padx=5)

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        self.guide_text = scrolledtext.ScrolledText(notebook, wrap=tk.WORD, font=("Courier", 10))
        notebook.add(self.guide_text, text="📝 Repair Guide")

        self.log_text = scrolledtext.ScrolledText(notebook, wrap=tk.WORD, font=("Courier", 10), state='disabled')
        notebook.add(self.log_text, text="📊 Execution Log")

        self.status_var = tk.StringVar()
        self.status_var.set(f"Ready | OS: {self.config['os_type'].upper()}")
        status_bar = tk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def browse_installer(self):
        path = filedialog.askopenfilename(
            title="Select Installer",
            filetypes=[("Executables", "*.exe *.sh *.deb *.run"), ("All Files", "*.*")]
        )
        if path:
            self.file_entry.delete(0, tk.END)
            self.file_entry.insert(0, path)

    def upload_screenshot(self):
        """Let user select an existing screenshot"""
        img_path = filedialog.askopenfilename(
            title="Select Error Screenshot",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.tiff"), ("All Files", "*.*")]
        )
        if not img_path:
            return

        os.makedirs("screenshots", exist_ok=True)
        dest = "screenshots/latest.png"

        try:
            with open(img_path, 'rb') as src, open(dest, 'wb') as dst:
                dst.write(src.read())
            self.log(f"✅ Uploaded: {img_path}")
            self.log("🖼️ OCR processing started...")
            subprocess.run(["python", "scripts/ocr_extract.py"], check=True)
            self.log("📄 OCR completed. Use 'Analyze Issue' next.")
        except Exception as e:
            self.log(f"❌ Failed to process image: {e}")

    def log(self, message):
        self.log_text.config(state='normal')
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state='disabled')

    def update_guide(self):
        try:
            if os.path.exists("notes.txt"):
                with open("notes.txt", "r", encoding="utf-8") as f:
                    content = f.read()
                self.guide_text.delete(1.0, tk.END)
                self.guide_text.insert(tk.END, content)
        except Exception as e:
            self.log(f"Error reading notes.txt: {e}")

    def start_analysis(self):
        software = self.software_entry.get().strip()
        issue_input = self.issue_entry.get().strip()

        if not software:
            messagebox.showwarning("Input Error", "Please enter software name.")
            return

        self.log(f"🔍 Analyzing: {software}")
        self.status_var.set("Generating repair plan...")

        def run_ai():
            try:
                # Run AI brain
                result = subprocess.run(
                    ["python", "ai_repair_brain.py", software, issue_input],
                    text=True,
                    capture_output=True
                )
                self.update_guide()
                if result.returncode == 0:
                    self.log("✅ Repair plan generated.")
                else:
                    self.log(f"❌ AI Error: {result.stderr}")
            except Exception as e:
                self.log(f"❌ Failed to run AI: {e}")
            finally:
                self.status_var.set("Ready")

        thread = threading.Thread(target=run_ai, daemon=True)
        thread.start()

    def run_repair(self):
        if not os.path.exists("action_plan.json"):
            messagebox.showwarning("No Plan", "No repair plan found. Click 'Analyze Issue' first.")
            return

        self.log("🚀 Starting repair execution...")
        self.status_var.set("Running repairs...")

        def run_exec():
            try:
                process = subprocess.Popen(
                    [self.config["rust_executor_path"], "--command", "execute"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1
                )

                for line in process.stdout:
                    self.log(line.strip())

                process.wait()
                self.update_guide()
                if process.returncode == 0:
                    self.log("🎉 SUCCESS! The repair completed.")
                    self.status_var.set("Repair completed successfully!")
                else:
                    self.log("❌ Repair failed.")
                    self.status_var.set("Repair failed.")
            except Exception as e:
                self.log(f"❌ Execution error: {e}")

        thread = threading.Thread(target=run_exec, daemon=True)
        thread.start()

    def clear_all(self):
        self.software_entry.delete(0, tk.END)
        self.issue_entry.delete(0, tk.END)
        self.file_entry.delete(0, tk.END)  # Also clear installer path
        self.guide_text.delete(1.0, tk.END)
        self.log_text.config(state='normal')
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state='disabled')
        self.status_var.set(f"Cleared. Ready | OS: {self.config['os_type'].upper()}")

if __name__ == "__main__":
    root = tk.Tk()
    app = RepairGUI(root)
    root.mainloop()