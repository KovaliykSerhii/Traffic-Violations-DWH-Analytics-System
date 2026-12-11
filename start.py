import os
import sys
import subprocess
import webbrowser
import time


def find_flutter_command():
    candidates = []

    flutter_home = os.environ.get("FLUTTER_HOME")
    if flutter_home:
        candidates.append(os.path.join(flutter_home, "bin", "flutter.bat"))

    candidates.append(os.path.join(os.path.expanduser("~"), "flutter", "bin", "flutter.bat"))

    for path_entry in os.environ.get("PATH", "").split(os.pathsep):
        if path_entry:
            candidates.append(os.path.join(path_entry, "flutter.bat"))

    for candidate in candidates:
        if os.path.isfile(candidate):
            return os.path.abspath(candidate)

    return None


def kill_port(port: int):
    try:
        result = subprocess.run(
            ["netstat", "-ano"],
            capture_output=True, text=True
        )
        pids = set()
        for line in result.stdout.splitlines():
            if f":{port}" in line and "LISTENING" in line:
                parts = line.strip().split()
                if parts:
                    pids.add(parts[-1])
        for pid in pids:
            try:
                subprocess.run(["taskkill", "/F", "/PID", pid],
                               capture_output=True)
                print(f"  Зупинено старий процес PID {pid} на порту {port}")
            except Exception:
                pass
    except Exception:
        pass

def main():
    root_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(root_dir)

    print("=" * 65)
    print(" ЗАПУСК DWH 'АНАЛIЗ ПОРУШЕНЬ ПДР' (BIG DATA)")
    print("=" * 65)

    print("\n[1/3] Перевiрка DWH та генерацiя Big Data...")
    init_script = os.path.join(root_dir, "backend", "init_db.py")
    res = subprocess.run([sys.executable, init_script])
    if res.returncode != 0:
        print("\n[ПОМИЛКА] Не вдалося пiдключитися до PostgreSQL.")
        print("Перевiрте пароль у backend/.env та чи запущено PostgreSQL.")
        input("Натиснiть Enter для виходу...")
        return

    print("\n[2/3] Запуск FastAPI бекенду на http://localhost:8001...")
    kill_port(8001)
    time.sleep(1)

    backend_dir = os.path.join(root_dir, "backend")
    subprocess.Popen(
        f'cmd /k "cd /d "{backend_dir}" && python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload"',
        creationflags=subprocess.CREATE_NEW_CONSOLE
    )
    time.sleep(3)

    print("\n[3/3] Вiдкриття Swagger UI в браузерi...")
    webbrowser.open("http://localhost:8001/docs")

    print("\n" + "=" * 65)
    print(" УСПIШНО ЗАПУЩЕНО!")
    print(" API + Аналiтика: http://localhost:8001")
    print(" Swagger UI:      http://localhost:8001/docs")
    print("=" * 65)

    flutter_command = find_flutter_command()
    if flutter_command:
        print("\nЗнайдено Flutter SDK! Запуск клiєнтського UI...")
        flutter_dir = os.path.join(root_dir, "flutter_app")
        subprocess.run([flutter_command, "run", "-d", "chrome"], cwd=flutter_dir)
    else:
        print("\n(Flutter SDK не знайдено. Запустiть вручну: cd flutter_app && flutter run -d chrome)")
        input("\nНатиснiть Enter для виходу...")

if __name__ == "__main__":
    main()
