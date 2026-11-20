"""The pipeline around the model: repair, failures, cost, logs (extract.py).

The model is replaced by a script (fake_llm): each call to the model takes the
next item from fake_llm.script. An Exception is raised; a number is the cost of
a good answer. No real model is ever called.

test-list.md lines covered here:
  - When the repair call also returns bad output, the result is REPAIR_EXHAUSTED
    and runs.jsonl has a line with that code.
  - When a repair happens, the cost adds up both calls.
Extra lines (failures and the injection defence), from the PDF's four areas:
  - A rate limit is not repaired and is logged.
  - A repair then a valid answer logs job.repair, then job.completed.
  - The ad is sent between <ad> markers and declared to be data.
  - A valid answer is returned with its cost, and every log line carries the ids.
"""
import pytest

import errors
import extract
import llm
from models import JobCard

AD = "Backend Engineer. Must have: Python."
AD_ID = "07"
REQUEST_ID = "req00001"


def _usage(cost):
    return llm.Usage(model="gpt-4o-mini", prompt_tokens=400, completion_tokens=90, cost_usd=cost)


def _malformed(cost=0.0003):
    """A malformed answer still cost money: the error carries its usage."""
    return errors.JobCardError(errors.LLM_MALFORMED_OUTPUT, "not valid JSON", usage=_usage(cost))


class _FakeLLM:
    def __init__(self):
        self.script = []  # Exception to raise, or a float = cost of a good answer
        self.calls = []  # the messages sent on each call


@pytest.fixture
def fake_llm(monkeypatch, make_card):
    fake = _FakeLLM()

    def structured_completion(messages, response_model, *args, **kwargs):
        # Copy: classify_job appends a repair message to the same list later.
        fake.calls.append([dict(m) for m in messages])
        item = fake.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return JobCard(**make_card()), _usage(item)

    monkeypatch.setattr(llm, "structured_completion", structured_completion)
    return fake


def _job_events(read_log):
    return [e for e in read_log() if e["event"].startswith("job.")]


def test_a_valid_answer_is_returned_with_its_cost(fake_llm):
    fake_llm.script = [0.0003]
    card, cost = extract.classify_job(AD, AD_ID, REQUEST_ID)
    assert card.title == "Backend Engineer (Python)"
    assert cost == pytest.approx(0.0003)
    assert len(fake_llm.calls) == 1


def test_a_repair_that_also_fails_ends_in_repair_exhausted_and_is_logged(fake_llm, read_log):
    fake_llm.script = [_malformed(), _malformed()]
    with pytest.raises(errors.JobCardError) as caught:
        extract.classify_job(AD, AD_ID, REQUEST_ID)
    assert caught.value.internal_error_code == errors.REPAIR_EXHAUSTED
    assert len(fake_llm.calls) == 2  # one try, one repair, no more
    failed = [e for e in _job_events(read_log) if e["event"] == "job.failed"]
    assert [e["internal_error_code"] for e in failed] == [errors.REPAIR_EXHAUSTED]


def test_the_cost_adds_up_both_calls_when_a_repair_happens(fake_llm):
    fake_llm.script = [_malformed(0.0003), 0.0003]
    _, cost = extract.classify_job(AD, AD_ID, REQUEST_ID)
    assert cost == pytest.approx(0.0006)


def test_a_rate_limit_is_not_repaired_and_is_logged(fake_llm, read_log):
    fake_llm.script = [errors.JobCardError(errors.LLM_RATE_LIMITED, "429 too many requests")]
    with pytest.raises(errors.JobCardError) as caught:
        extract.classify_job(AD, AD_ID, REQUEST_ID)
    assert caught.value.internal_error_code == errors.LLM_RATE_LIMITED
    assert len(fake_llm.calls) == 1  # never repaired
    failed = [e for e in _job_events(read_log) if e["event"] == "job.failed"]
    assert [e["internal_error_code"] for e in failed] == [errors.LLM_RATE_LIMITED]


def test_a_repair_then_a_valid_answer_logs_repair_then_completed(fake_llm, read_log):
    fake_llm.script = [_malformed(), 0.0003]
    extract.classify_job(AD, AD_ID, REQUEST_ID)
    names = [e["event"] for e in _job_events(read_log)]
    assert names == ["job.repair", "job.completed"]


def test_every_job_log_line_carries_the_request_id_and_the_ad_id(fake_llm, read_log):
    fake_llm.script = [_malformed(), 0.0003]
    extract.classify_job(AD, AD_ID, REQUEST_ID)
    events = _job_events(read_log)
    assert events  # something was logged
    assert all(e["request_id"] == REQUEST_ID and e["ad"] == AD_ID for e in events)


def test_the_ad_is_sent_between_ad_markers_and_declared_to_be_data(fake_llm):
    fake_llm.script = [0.0003]
    extract.classify_job(AD, AD_ID, REQUEST_ID)
    system, user = fake_llm.calls[0]
    assert system["role"] == "system" and user["role"] == "user"
    assert user["content"].startswith("<ad>")
    assert user["content"].rstrip().endswith("</ad>")
    assert AD in user["content"]
    assert "DATA" in system["content"]
