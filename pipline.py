from pathlib import Path
import uuid
from extract import classify_job
import errors

from ground import ground
from match import match
import yaml
import errors
import obslog


ROOT = Path(__file__).resolve().parent
ADS_DIR = ROOT / "ads"
ME_PATH = ROOT / "me.yaml"

def ad_ids():
    return sorted(p.stem for p in ADS_DIR.glob("*.txt"))
    

def read_ad(ad_id):
    if ad_id not in ad_ids():
        return None
    return (ADS_DIR / f"{ad_id}.txt").read_text(encoding="utf-8")

def analyze_ad(ad_text: str, ad_id: str):
    me = yaml.safe_load(ME_PATH.read_text(encoding="utf-8"))
    request_id = uuid.uuid4().hex[:8]
    obslog.log_event("run started", request_id, ad=ad_id)
    try:
        card, cost_usd = classify_job(ad_text, ad_id, request_id)
    except errors.JobCard as exc:
        code = exc.internal_error_code
        return {
            "status": "failed",
            "ad": ad_id,
            "request_id": request_id,
            "error_code": code,
            "message": errors.user_message(code), 
        }
    card, flags = ground(card, ad_text)
    result = {
            "ad": ad_id,
            "request_id": request_id,
            "cost_usd": round(cost_usd, 6),
            "flags": flags,
        }
    if not card.is_job_ad:
            return {**result, "status": "skipped", "message": errors.user_message(errors.NOT_A_JOB_AD)}
    return {**result, "status": "ok", "card": card.model_dump(), "score": match(card, me)}
                

