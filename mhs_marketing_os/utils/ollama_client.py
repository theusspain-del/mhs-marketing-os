import json
import urllib.request
import urllib.error

import config

def generate_ollama_response(system_prompt: str, user_message: str) -> str:
    """
    Call local Ollama /api/generate endpoint using standard urllib.
    This provides broader compatibility with older Ollama installations.
    """
    base_url = config.OLLAMA_BASE_URL.rstrip('/')
    url = f"{base_url}/api/generate"
    
    payload = {
        "model": config.MODEL_ID,
        "system": system_prompt,
        "prompt": user_message,
        "stream": False,
        "options": {
            "temperature": 0.2
        }
    }
    
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, 
        data=data, 
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST"
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result.get("response", "")
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        raise ConnectionError(f"Ollama returned HTTP {e.code} on {url}.\nPayload Model: {config.MODEL_ID}\nError Details: {error_body}")
    except urllib.error.URLError as e:
        raise ConnectionError(f"Failed to connect to Ollama at {url}. Is it running? Error: {e}")
