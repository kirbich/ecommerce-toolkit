import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PYTHON = sys.executable

STEPS = [
    "python/generate_data.py",
    "python/load_orders.py",
    "sql/init_db.py",
    "python/visualize_metrics.py",
]


def run(script):
    path = os.path.join(ROOT, script)
    print(f"\n>>> {script}")
    result = subprocess.run([PYTHON, path], cwd=ROOT)
    if result.returncode != 0:
        print(f"Ошибка в {script}. Остановка.")
        sys.exit(result.returncode)


if __name__ == "__main__":
    for script in STEPS:
        run(script)

    print("\nГотово.")
    print("HTML-дашборд: data/dashboard.html")
    print("Streamlit:     python -m streamlit run app.py")
    print("Мок-API:       python python/mock_api.py")