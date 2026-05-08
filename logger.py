import json
from datetime import datetime

LOG_FILE = "token_usage.log"

def log_token_usage(endpoint: str, prompt_tokens: int, completion_tokens: int, total_tokens: int):
    """Reusable token logger - Day 1 pattern"""
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "endpoint": endpoint,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens
    }
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")
    print(f"[TOKEN LOG] {endpoint} → prompt={prompt_tokens}, completion={completion_tokens}, total={total_tokens}")