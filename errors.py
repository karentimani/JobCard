LLM_MALFORMED_OUTPUT = "LLM_MALFORMED_OUTPUT"
LLM_RATE_LIMITED = "LLM_RATE_LIMITED"
LLM_TIMEOUT = "LLM_TIMEOUT"

TOOL_ORDER_API_TIMEOUT = "TOOL_ORDER_API_TIMEOUT"
TOOL_ORDER_API_ERROR = "TOOL_ORDER_API_ERROR"
TOOL_ORDER_NOT_FOUND = "TOOL_ORDER_NOT_FOUND"

VALIDATION_SCHEMA_FAILED = "VALIDATION_SCHEMA_FAILED"
VALIDATION_BUSINESS_RULE_FAILED = "VALIDATION_BUSINESS_RULE_FAILED"
REPAIR_EXHAUSTED = "REPAIR_EXHAUSTED"

BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
GUARDRAIL_INJECTION_SUSPECTED = "GUARDRAIL_INJECTION_SUSPECTED"

STREAM_DISCONNECTED = "STREAM_DISCONNECTED"

INTERNAL_UNEXPECTED = "INTERNAL_UNEXPECTED"

class JobCardError(Exception):
    def __int__(self, internal_error_code: str, detail:str = ""):
        self.internal_error_code = internal_error_code
        self.detail = detail
        super().__init__(f"{internal_error_code}: {detail}")

_USER_MESSAGES: dict[str, str] = {
    REPAIR_EXHAUSTED: (
        "We couldn't generate a reliable resolution for this ticket. "
        "It has been routed to a human agent."
    ),
}

_DEFAULT_USER_MESSAGE = (
    "Something went wrong on our side while handling this ticket. "
    "It has been routed to a human agent."
)

def user_message(internal_error_code: str) -> str:
    """The safe, user-visible message for an error code."""
    # dict.get with a default: an unknown code still gets a polite message.
    return _USER_MESSAGES.get(internal_error_code, _DEFAULT_USER_MESSAGE)