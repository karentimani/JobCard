'''markdown
#AGENTS.md
-Python 3.11.4, Pydantic v2. The output model is JobCard in models.py.
-Only llm.py talks to the model provider.
-Failures use a code from errors.py. Users never see str(exc).
-Events: obslog.log_event (event, request_id, **fields), one json line in logs/runs.json1. No print() debugging.
-The model proposes; code decides. Grounding (ground.py) and the match (match.py) never call the model .
- Tests run offline: monkeypatch llm.py. Never call a real model from a test.
- Ask before adding a dependency.
- Run `python -m pytest` before you say "done".
'''

