import urllib.request
import json
API_KEY = "AIzaSyCTeMnWpncSSCWzUTUVhJCMGwd04zgpXTs"
url = f"https://generativelanguage.googleapis.com/v1beta/models?key={API_KEY}"
try:
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as response:
        data = json.loads(response.read().decode())
        print("Available Gemini 1.5 models:")
        for model in data.get("models", []):
            if "gemini" in model["name"]:
                print(model["name"])
except Exception as e:
    print("Error:", e)
