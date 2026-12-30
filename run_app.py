#!/usr/bin/env python3
"""
ScholarGuide AI — Unified Launcher
Starts FastAPI backend + Streamlit frontend with a single command.
"""
import subprocess
import sys
import os
import time
import signal
import atexit
import requests
import threading

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
processes = []

def cleanup(signum=None, frame=None):
    print("\n🛑 Shutting down ScholarGuide AI...")
    for p in processes:
        try:
            p.terminate()
        except Exception:
            pass
    for p in processes:
        try:
            p.wait(timeout=5)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass
    print("✅ All services stopped.")
    sys.exit(0)

signal.signal(signal.SIGINT, cleanup)
signal.signal(signal.SIGTERM, cleanup)
atexit.register(cleanup)

def wait_for_backend(timeout=30):
    print("⏳ Waiting for backend to start...")
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get("http://localhost:8000/health", timeout=2)
            if r.status_code == 200:
                print("✅ Backend is ready on http://localhost:8000")
                return True
        except Exception:
            pass
        time.sleep(1)
    print("⚠️  Backend did not respond in time. Starting frontend anyway...")
    return False

def stream_logs(proc, label):
    for line in proc.stdout:
        print(f"[{label}] {line.rstrip()}")

def main():
    os.chdir(PROJECT_ROOT)

    # 1. Start Backend
    print("🚀 Starting FastAPI backend...")
    backend = subprocess.Popen(
        [sys.executable, "app/main.py"],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    processes.append(backend)

    t = threading.Thread(target=stream_logs, args=(backend, "BACKEND"), daemon=True)
    t.start()

    # 2. Wait for backend
    wait_for_backend()

    # 3. Start Frontend
    print("🚀 Starting Streamlit frontend...")
    frontend = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "frontend/streamlit_app.py",
         "--server.headless", "true", "--browser.gatherUsageStats", "false"],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    processes.append(frontend)

    t2 = threading.Thread(target=stream_logs, args=(frontend, "FRONTEND"), daemon=True)
    t2.start()

    print("\n" + "="*55)
    print("🎓 ScholarGuide AI is running!")
    print("   Frontend: http://localhost:8501")
    print("   Backend:  http://localhost:8000")
    print("   API Docs: http://localhost:8000/docs")
    print("="*55 + "\n")

    try:
        while True:
            time.sleep(1)
            for p in processes:
                if p.poll() is not None:
                    print(f"⚠️  Process {p.pid} exited unexpectedly.")
                    cleanup()
                    return
    except KeyboardInterrupt:
        cleanup()

if __name__ == "__main__":
    main()