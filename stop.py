import os
import subprocess
import sys


PROJECT_DIR = os.path.dirname(os.path.abspath(__file__)).lower()
BACKEND_PORT = 8001


def get_processes():
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "Get-CimInstance Win32_Process | "
            "Select-Object ProcessId,ParentProcessId,CommandLine | "
            "ConvertTo-Json -Compress",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0 or not result.stdout.strip():
        return []

    import json

    data = json.loads(result.stdout)
    if isinstance(data, dict):
        return [data]
    return data


def get_pids_on_port(port):
    result = subprocess.run(
        ["netstat", "-ano", "-p", "TCP"],
        capture_output=True,
        text=True,
        encoding="oem",
        errors="replace",
    )
    pids = set()
    local_suffix = f":{port}"
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0].upper() == "TCP":
            if parts[1].endswith(local_suffix) and parts[3].upper() == "LISTENING":
                pids.add(parts[4])
    return pids


def stop_process_tree(pid):
    result = subprocess.run(
        ["taskkill", "/PID", str(pid), "/T", "/F"],
        capture_output=True,
        text=True,
        encoding="oem",
        errors="replace",
    )
    return result.returncode == 0


def main():
    if sys.platform != "win32":
        print("Цей скрипт призначений для Windows.")
        return 1

    processes = get_processes()
    pids_to_stop = get_pids_on_port(BACKEND_PORT)

    for process in processes:
        command_line = (process.get("CommandLine") or "").lower()
        if PROJECT_DIR in command_line and (
            "uvicorn" in command_line
            or "flutter_tools.snapshot" in command_line
            or "flutter run" in command_line
        ):
            pids_to_stop.add(str(process["ProcessId"]))

    if not pids_to_stop:
        print("Процеси цього проєкту не знайдено.")
        return 0

    stopped = 0
    for pid in sorted(pids_to_stop):
        if stop_process_tree(pid):
            print(f"Зупинено процес і дочірні процеси: PID {pid}")
            stopped += 1

    print(f"Завершено груп процесів: {stopped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
