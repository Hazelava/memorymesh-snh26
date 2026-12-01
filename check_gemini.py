"""Run this first: python check_gemini.py  -> confirms your key + which model works."""
import requests
from memorymesh import config

key = config.api_key()
if not key:
    raise SystemExit("No key found. Put GEMINI_API_KEY=... in a .env file (see .env.example).")
print("Key found (hidden). Testing models in order:", config.model_chain())
for model in config.model_chain():
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": key, "Content-Type": "application/json"},
        json={"contents": [{"parts": [{"text": "Reply with the single word: ready"}]}]}, timeout=40)
    print(f"  {model}: HTTP {r.status_code}", "OK" if r.status_code == 200 else r.text[:160])
    if r.status_code == 200:
        print("  -> Use this model:  GEMINI_MODEL=" + model)
        break
else:
    print("No model worked. List what your key can use:  "
          "https://generativelanguage.googleapis.com/v1beta/models  (send header x-goog-api-key)")
