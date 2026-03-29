import json
import urllib.request

API_KEY = "sk-cp-cecuJXUktMqRMd4UnLWjtBQtsm3TpuQbfEfgdB9MKWguxOQYr22M596IrfgnN2EB5fGgUgpLrqShGnRHwCHG2VDLP4qct8coeC3FYVOLdX8KsJGwa-X7RuQ"
GROUP_ID = "2037915340129710266"

url = "https://api.minimax.chat/v1/text/chatcompletion_v2"

payload = {
    "model": "abab6.5s-chat",
    "messages": [
        {"role": "user", "content": "hello"}
    ]
}

req = urllib.request.Request(
    url,
    data=json.dumps(payload).encode('utf-8'),
    headers={
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "GroupId": GROUP_ID
    },
    method="POST"
)

try:
    with urllib.request.urlopen(req) as response:
        print(response.read().decode('utf-8'))
except Exception as e:
    print("HTTP Error:", e)
    if hasattr(e, 'read'):
        print(e.read().decode())
