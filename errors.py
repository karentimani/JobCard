LLM_MALFORMED_OUTPUT = "LLM_MALFORMED_OUTPUT"
LLM_RATE_LIMITED = "LLM_RATE_LIMITED"
LLM_TIMEOUT = "LLM_TIMEOUT"

REPAIR_EXHAUSTED = "REPAIR_EXHAUSTED"

NOT_A_JOB_AD = "NOT_A_JOB_AD"

VALIDATION_SCHEMA_FAILED = "VALIDATION_SCHEMA_FAILED"
VALIDATION_BUSINESS_RULE_FAILED = "VALIDATION_BUSINESS_RULE_FAILED"

BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
GUARDRAIL_INJECTION_SUSPECTED = "GUARDRAIL_INJECTION_SUSPECTED"

STREAM_DISCONNECTED = "STREAM_DISCONNECTED"

INTERNAL_UNEXPECTED = "INTERNAL_UNEXPECTED"

class JobCardError(Exception):
    def __init__(self, internal_error_code: str, detail:str = "", usage:object|None = None):
        self.internal_error_code = internal_error_code
        self.detail = detail
        self.usage = usage
        super().__init__(f"{internal_error_code}: {detail}")

_USER_MESSAGES: dict[str, str] = {
    LLM_RATE_LIMITED: "The AI service is busy. Please try again in a minute.",
    LLM_TIMEOUT: "The AI service took too long to answer. Please try again.",
    REPAIR_EXHAUSTED: "Could not read this ad into a card.",
    NOT_A_JOB_AD: "This text is not a job ad, so no card was made.",
}
_DEFAULT_USER_MESSAGE = "Something went wrong with this ad."

def user_message(internal_error_code: str) -> str:
    """The safe, user-visible message for an error code."""
    # dict.get with a default: an unknown code still gets a polite message.
    return _USER_MESSAGES.get(internal_error_code, _DEFAULT_USER_MESSAGE)