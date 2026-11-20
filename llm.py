import os
import openai
import anthropic
from dotenv import load_dotenv
from pydantic import BaseModel
from functools import lru_cache
import errors
import pydantic
from collections.abc import Iterator

load_dotenv()

PROVIDER = (os.getenv("LLM_PROVIDER") or "openai").strip().lower()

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
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50}, 
    "claude-haiku-4-5": {"input": 1.00, "output": 5.00},
}

OPENROUTER_ROUTING = {"provider": {"require_parameters": True}}


ANTHROPIC_MIN_MAX_TOKENS = 16000
ANTHROPIC_EFFORT = (os.getenv("ANTHROPIC_EFFORT") or "").strip().lower() or None

class Usage(BaseModel):
    '''Tokens and dollars from one LLM call. Callers add `cost_usd` up per card,
    so every run can report what it spent,'''
    model: str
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
    return (prompt_tokens*prices["input"] + completion_tokens*prices["output"]) / 1_000_000

def _usage(response_usage, model:str) -> Usage:
    if PROVIDER == "anthropic":
        prompt, completion = response_usage.input_tokens,response_usage.output_tokens
    else:
        prompt, completion = response_usage.prompt_tokens, response_usage.completion_tokens

    return Usage(
        model = model,
        prompt_tokens = prompt,
        completion_tokens = completion,
        cost_usd = _cost_usd(model, prompt, completion)
    )

def _require(name:str) -> str:
    """An env var that must be set. A value still reading "your-..." is the .env.example
    placeholder, so it counts as unset"""
    value = (os.getenv(name) or "").strip()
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

def structured_completion(messages: list[dict], response_model:type[BaseModel], model: str | None= None, temperature: float= 0.0, max_output_tokens: int = 1024)-> tuple[BaseModel, Usage]:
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
            temperature = temperature,
            max_tokens = max_output_tokens,
            extra_body=OPENROUTER_ROUTING if PROVIDER == "openrouter" else None,
        )
    except openai.LengthFinishReasonError as exc:
            raise errors.JobCardError(errors.LLM_MALFORMED_OUTPUT, f"output truncated: {exc}") from exc
    except openai.RateLimitError as exc:
        raise errors.JobCardError(errors.LLM_RATE_LIMITED, str(exc)) from exc
    except openai.APITimeoutError as exc:
        raise errors.JobCardError(errors.LLM_TIMEOUT, str(exc)) from exc
    except openai.APIError as exc:  
        raise errors.JobCardError(errors.INTERNAL_UNEXPECTED, f"{type(exc).__name__}: {exc}") from exc
    
    message = response.choices[0].message
    if message.parsed is None: 
        raise errors.JobCardError(errors.LLM_MALFORMED_OUTPUT, message.refusal or "no parsed output",usage=_usage(response.usage, model))
  
    return message.parsed, _usage(response.usage, model)

def _anthropic_structured(messages: list[dict], response_model: type[BaseModel], model: str, max_output_tokens: int) -> tuple[BaseModel, Usage]:
    """The Anthropic version of the call above. `messages.parse` sends the
    Pydantic model as the output format and validates the reply into
    `parsed_output`; the stop_reason checks name truncation and refusals."""
    try:
        response = _client().messages.parse(
            **_anthropic_kwargs(messages,model,max_output_tokens),
            output_format = response_model,
        )
    except anthropic.RateLimitError as exc:
        raise errors.JobCardError(errors.LLM_RATE_LIMITED, str(exc)) from exc
    except anthropic.APIConnectionError as exc: 
        raise errors.JobCardError(errors.LLM_TIMEOUT, str(exc)) from exc
    except anthropic.APIError as exc:  
        raise errors.JobCardError(errors.INTERNAL_UNEXPECTED, f"{type(exc).__name__}: {exc}") from exc
    except pydantic.ValidationError as exc:
        raise errors.JobCardError(errors.LLM_MALFORMED_OUTPUT, str(exc)) from exc
    if response.stop_reason == "max_tokens":
        raise errors.JobCardError(errors.LLM_MALFORMED_OUTPUT, "output truncated: hit max_tokens")
    if response.stop_reason == "refusal" or response.parsed_output is None:
        detail = "refused" if response.stop_reason == "refusal" else "no parsed output"
        raise errors.JobCardError(errors.LLM_MALFORMED_OUTPUT, detail)
    return response.parsed_output, _usage(response.usage, model)

def text_completion(messages: list[dict], model: str | None = None, temperature: float = 0.0,max_output_tokens: int = 1024,) -> tuple[str, Usage]:
    model = model or DEFAULT_MODEL
    if PROVIDER == "anthropic":
        try:
            response = _client().messages.create(**_anthropic_kwargs(messages, model, max_output_tokens))
        except anthropic.RateLimitError as exc:
            raise errors.JobCardError(errors.LLM_RATE_LIMITED, str(exc)) from exc
        except anthropic.APIConnectionError as exc:
            raise errors.JobCardError(errors.LLM_TIMEOUT, str(exc)) from exc
        except anthropic.APIError as exc:
            raise errors.JobCardError(errors.INTERNAL_UNEXPECTED, f"{type(exc).__name__}: {exc}") from exc
        text = "".join(block.text for block in response.content if block.type == "text")
        return text, _usage(response.usage, model)
    try:
        response = _client().chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_output_tokens,
        )
    except openai.RateLimitError as exc:
        raise errors.JobCardError(errors.LLM_RATE_LIMITED, str(exc)) from exc
    except openai.APITimeoutError as exc:
        raise errors.JobCardError(errors.LLM_TIMEOUT, str(exc)) from exc
    except openai.APIError as exc: 
        raise errors.JobCardError(errors.INTERNAL_UNEXPECTED, f"{type(exc).__name__}: {exc}") from exc
    return response.choices[0].message.content or "", _usage(response.usage, model)


def stream_text(
    messages: list[dict],
    model: str | None = None,
    temperature: float = 0.0,
    max_output_tokens: int = 1024,
) -> Iterator[str]:
    """Yield text deltas as they arrive. Only ever used for the customer reply
    (checkpoint 02+); machine output must never stream partially.

    Streaming: the provider sends the reply in small pieces ("deltas") as the
    model writes it, so a person sees words appear instead of waiting for the
    whole answer. This is a generator: `yield` hands each piece to the caller's
    for loop as soon as it arrives.

    No Usage comes back: this version neither asks for stream usage nor
    returns it, so a streamed call goes unpriced. Checkpoint 02 adds both."""
    model = model or DEFAULT_MODEL
    if PROVIDER == "anthropic":
        try:
            with _client().messages.stream(**_anthropic_kwargs(messages, model, max_output_tokens)) as stream:
                yield from stream.text_stream
        except anthropic.RateLimitError as exc:
            raise errors.JobCardError(errors.LLM_RATE_LIMITED, str(exc)) from exc
        except anthropic.APIConnectionError as exc:
            raise errors.JobCardError(errors.LLM_TIMEOUT, str(exc)) from exc
        except anthropic.APIError as exc:
            raise errors.JobCardError(errors.INTERNAL_UNEXPECTED, f"{type(exc).__name__}: {exc}") from exc
        return
    try:
        stream = _client().chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_output_tokens,
            stream=True,
        )
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    except openai.RateLimitError as exc:
        raise errors.JobCardError(errors.LLM_RATE_LIMITED, str(exc)) from exc
    except openai.APITimeoutError as exc:
        raise errors.JobCardError(errors.LLM_TIMEOUT, str(exc)) from exc
    except openai.APIError as exc:  # auth, bad request, content filter, connection
        raise errors.JobCardError(errors.INTERNAL_UNEXPECTED, f"{type(exc).__name__}: {exc}") from exc



