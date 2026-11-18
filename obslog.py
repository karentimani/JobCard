from pathlib import Path
from typing import Any
from datetime import datetime, timezone
import json
from models import JobCard

LOG_PATH = Path(__file__).resolve().parent / "logs" / "runs.jsonl"

def log_event(event:str, request_id: str, **fields:Any ) ->None:
    record = {
        "ts": datetime.now(timezone.utc).isformat(),
        "request_id": request_id,
        "event": event,
        **fields,
    }

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_accii = False) + "\n")




            








