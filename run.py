from __future__ import annotations

import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path


ROOT = Path(__file__).resolve().parent
API_PORT = 8000
FRONTEND_PORT = 8081
 

def wait_for_port(port: int, host: str = "127.0.0.1", timeout: float = 15.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.5)
            if sock.connect_ex((host, port)) == 0:
                return True
        time.sleep(0.2)
    return False


def start_process(command: list[str]) -> subprocess.Popen:
    kwargs: dict[str, object] = {"cwd": str(ROOT)}
    if sys.platform.startswith("win"):
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    return subprocess.Popen(command, **kwargs)


def shutdown_processes(processes: list[subprocess.Popen]) -> None:
    for process in processes:
        if process.poll() is None:
            process.terminate()

    time.sleep(0.6)

    for process in processes:
        if process.poll() is None:
            process.kill()


def main() -> None:
    api_command = [
        sys.executable,
        "-m",
        "uvicorn",
        "api.server:app",
        "--host",
        "127.0.0.1",
        "--port",
        str(API_PORT),
    ]
    frontend_command = [
        sys.executable,
        "-m",
        "http.server",
        str(FRONTEND_PORT),
        "--bind",
        "127.0.0.1",
        "--directory",
        str(ROOT / "frontend"),
    ]

    processes = [start_process(api_command), start_process(frontend_command)]

    try:
        if not wait_for_port(API_PORT):
            raise RuntimeError("FastAPI backend failed to start on port 8000.")
        if not wait_for_port(FRONTEND_PORT):
            raise RuntimeError("Frontend static server failed to start on port 8081.")

        frontend_url = f"http://127.0.0.1:{FRONTEND_PORT}/index.html"
        print("AutoDrive-Braking is running.")
        print(f"API: {f'http://127.0.0.1:{API_PORT}/api/health'}")
        print(f"Frontend: {frontend_url}")
        print("Press Ctrl+C to stop both services.")
        webbrowser.open(frontend_url)

        while True:
            for process in processes:
                if process.poll() is not None:
                    raise RuntimeError("One of the background services exited unexpectedly.")
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\nStopping services...")
    finally:
        shutdown_processes(processes)


if __name__ == "__main__":
    main()
