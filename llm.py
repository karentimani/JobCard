import os
import openai
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

PROVIDER = (os.getenv("LLM_PROVIDER") or "openai").strip().lower

if PROVIDER not in {"openai", "anthropic"}:
    raise RuntimeError(f"LLM_PROVIDER={PROVIDER!r} is not supported — use 'azure', 'openai','anthropic'")

if PROVIDER == "anthropic":
    DEFAULT_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5")
else:
    DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

PRICE_TABLE: dict[str,dict[str,float]] = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4.1-mini": {"input": 0.40, "output": 1.60},
    "gpt-4.1-nano": {"input": 0.10, "output": 0.40},
    "gpt-4.1": {"input": 2.00, "output": 8.00},
    "claude-opus-5-5": {"input": 4.00, "output": 20.00},
    "claude-sonnet-5-5": {"input": 2.00, "output": 10.00},
    "claude-sonnet-5": {"input": 2.00, "output": 10.00},
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50},  # prompts up to 100K tokens
    "claude-haiku-4-5": {"input": 1.00, "output": 5.00},
}

OPENROUTER_ROUTING = {"provider": {"require_parameters": True}}


ANTHROPIC_MIN_MAX_TOKENS = 16000
ANTHROPIC_EFFORT = (os.getenv("ANTHROPIC_EFFORT") or "").strip().lower() or None

class Usage(BaseModel):
    '''Tokens and dollars from one LLM call. Callers add `cost_usd` up per card,
    so every run can report what it spent,'''

    prompt_tokens: int
    completion_tokens: int
    cost_usd: float

def _cost_usd(model:str, prompt_tokens:int, completion_tokens:int) -> float:
    prices = PRICE_TABLE.get(model)
    if prices is None:
        families = [family for family in PRICE_TABLE if family in model.lower()]
        if not families:
            return 0.0
        prices = PRICE_TABLE[max(families,key=len)]
    return (prompt_tokens*prices["input"] + completion_tokens*prices["output"])

def _usage(response_usage, model:str) -> Usage:
    if PROVIDER == "anthropic":
        prompt, completion = response_usage.input_tokens,response_usage.output_tokens
    else:
        prompt, completion = response_usage.prompt_tokens, response_usage.completion_tokens

    return Usage(
        prompt_tokens = prompt,
        completion_tokens = completion,
        cost_usd = _cost_usd(model, prompt, completion)
    )

def _require(name:str) -> str:
    """An env var that must be set. A value still reading "your-..." is the .env.example
    placeholder, so it counts as unset"""
    value = os.getenv(name or "").strip()
    if not value or value.startswith("your-"):
        raise RuntimeError(f"{name} is not set — fill it in the repo .env ")
    return value




