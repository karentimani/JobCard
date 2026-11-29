import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv
import errors 
import obslog
from extract import classify_job

from rich.console import Console
from rich.table import Table

from ground import ground
from match import match
import yaml

ADS_DIR = Path(__file__).resolve().parent / "ads"
ME_PATH = Path(__file__).resolve().parent / "me.yaml"

me = yaml.safe_load(ME_PATH.read_text(encoding="utf-8"))

def _salary(card) -> str:
    low,high = card.salary_min, card.salary_max
    if low is None and high is None:
        return "-"
    currency = card.currency or ""
    if low is not None and high is not None:
        return f"{low}-{high} {currency}".strip()
    if high is not None:
        return f"up to {high} {currency}".strip()
    return f"from {low} {currency}".strip()


def main(ad_ids: list[str]) -> None:
    console = Console()
    table = Table(title = f"JobCard: {len(ad_ids)} ads")
    for column in ("ad", "title", "mode", "salary", "flags", "request", "cost","score"):
        table.add_column(column)

    cards = skipped = failed = 0
    total_cost = 0.0
    for ad_id in ad_ids:
        path = ADS_DIR / f"{ad_id}.txt"
        if not path.exists():
            table.add_row(ad_id,f"no file {path.name} in ads","-","-","-","-","-","-")
            continue
        ad_text = path.read_text(encoding="utf-8")
        request_id = uuid.uuid4().hex[:8]
        obslog.log_event("run started",request_id,ad = ad_id)
        try:
            card, cost_usd = classify_job(ad_text, ad_id, request_id)
        except errors.JobCardError as exc:
            failed +=1
            table.add_row(ad_id, f"FAILED ({exc.internal_error_code})", "-", "-", "-", request_id, "-", "-")
            console.print(f"{ad_id}: {errors.user_message(exc.internal_error_code)}")
            continue
        total_cost += cost_usd
        card, flags = ground(card, ad_text)
        if not card.is_job_ad:
            skipped += 1 
            table.add_row(ad_id, "(not a job ad)", "-", "-","NOT_A_JOB_AD", request_id, f"${cost_usd:.5f}","-")
            continue
        cards += 1
        score = match(card,me)
        
        table.add_row(
            ad_id,
            card.title,
            card.work_mode,
            _salary(card),
            ", ".join(flags) or "-",
            request_id,
            f"${cost_usd:.5f}",
            f"{score}%"

        )
 
    console.print(table)
    console.print(
        f"{len(ad_ids)} ads · {cards} cards · {skipped} skipped · {failed} failed · "
        f"total ${total_cost:.5f} · log: {obslog.LOG_PATH}"
    )

if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--all"]:
        ids = sorted(p.stem for p in ADS_DIR.glob("*.txt"))
    else:
        ids = [a.zfill(2) for a in args]
    if not ids:
        print("usage: python main.py 07 | python main.py 05 11 14 18 | python main.py --all")
        sys.exit(1)
    main(ids)
