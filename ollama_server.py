import os
import subprocess
import time
import urllib.request

URL = "http://127.0.0.1:11434/api/tags"


def is_up() -> bool:
    try:
        urllib.request.urlopen(URL, timeout=2)
        return True
    except Exception:
        return False


def ensure_ollama(wait: int = 60) -> bool:
    if is_up():
        return True
    env = dict(os.environ)
    env["OLLAMA_NUM_PARALLEL"] = "1"
    env["OLLAMA_MAX_LOADED_MODELS"] = "1"
    env["OLLAMA_KEEP_ALIVE"] = "60m"
    log = open("ollama.log", "a")
    subprocess.Popen(["ollama", "serve"], stdout=log, stderr=subprocess.STDOUT,
                     start_new_session=True, env=env)
    for _ in range(wait):
        if is_up():
            return True
        time.sleep(1)
    raise RuntimeError("Ollama did not start. Check ollama.log")
