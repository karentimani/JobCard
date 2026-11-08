import os
import openai
import anthropic
from dotenv import load_dotenv
from pydantic import BaseModel
from functools import lru_cache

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

@lru_cache(maxsize = 1)
def _client() -> openai.OpenAI | anthropic.Anthropic:
    if PROVIDER == "anthropic":
        return anthropic.Anthropic(api_key=_require("ANTHROPIC_API_KEY"))
    return openai.OpenAI(api_key=_require("OPENAI_API_KEY"))

def _anthropic_kwargs(messages: list[dict], model:str, max_output_tokens: int) -> dict:
    """OpenAI-style messages -> Messages API arguments. No `temperature`:
    current Claude models reject sampling params.

    The rest of the code always builds OpenAI-style message lists. This
    function is the adapter: Anthropic wants the system text in its own
    `system` argument instead of as a message with role "system"."""
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    kwargs: dict = {
        "model": model,
        "max_tokens": max(max_output_tokens, ANTHROPIC_MIN_MAX_TOKENS),
        "messages": [m for m in messages if m["role"] != "system"],
    }
    if system:
        kwargs["system"] = system
    if ANTHROPIC_EFFORT:
        kwargs["output_config"] = {"effort": ANTHROPIC_EFFORT}
    return kwargs

def structured_completion(messages: list[dict], response_model:type[BaseModel], model: str | None= None, tempreture: float= 0.0, max_output_tokens: int = 1024)-> tuple[BaseModel, Usage]:
    """One LLM call that must return a valid `response_model` instance.

    Uses the provider's structured-output mode (json_schema). Provider
    exceptions never escape this module; they're mapped to taxonomy codes:
    rate limits and timeouts get their own codes, every other provider error
    (a bad key, a bad request, a content filter) is INTERNAL_UNEXPECTED.

    Structured outputs, in one line: instead of asking "please reply in JSON"
    and hoping, we send the provider the exact schema and it only produces
    replies that match it.
    """
    model = model or DEFAULT_MODEL
    if PROVIDER == "anthropic":
        return _anthropic_structured(messages, response_model, model, max_output_tokens)
    try:
        response = _client().beta.chat.completions.parse(
            model = model,
            messages = messages,
            response_format = response_model,
            tempreture = tempreture,
            max_tokens = max_output_tokens,
            extra_body=OPENROUTER_ROUTING if PROVIDER == "openrouter" else None,
        )
        except openai




