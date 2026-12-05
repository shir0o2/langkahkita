"""Menjalankan ketiga node sekaligus. Hentikan dengan Ctrl+C."""
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

folder = Path(__file__).resolve().parent
proses = [subprocess.Popen([sys.executable, str(folder / f)])
          for f in ("server_pesanan.py", "server_web.py", "server_promo.py")]
try:
    time.sleep(1.5)
    webbrowser.open("http://127.0.0.1:8000")
    for p in proses:
        p.wait()
except KeyboardInterrupt:
    pass
finally:
    for p in proses:
        p.terminate()
