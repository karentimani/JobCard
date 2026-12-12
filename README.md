# JobCard

Paste in a messy job ad, get back a clean card and a score for how well it fits you.

I built this while learning AI engineering. An AI model reads each ad and fills in a card (title, level, work mode, salary, required skills). Then Python double-checks the model's answer against the ad and scores it against my own skills. The model suggests, the code decides.

```
ad.txt  ->  model fills a card  ->  code checks it against the ad  ->  code scores it vs me.yaml  ->  table
```

## Try it

You need Python 3.11+ and an OpenAI API or anthropic.

```
git clone https://github.com/karentimani/JobCard.git
cd JobCard
python -m venv .venv
.venv\Scripts\activate           
pip install -r requirements.txt
```

Create a `.env` file:

LLM_PROVIDER=openai

OPENAI_API_KEY=
OPENAI_MODEL=
OPENAI_EMBEDDING_MODEL=

ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=

Put your skills in `me.yaml`:

```yaml
skills: [Python, SQL, Docker]
target_seniority: junior
```

Then run it:

```
python main.py 07        # one ad (cheap way to start)
python main.py --all     # every ad in ads/
```

Want to use your own ads? Drop them into `ads/` as `21.txt`, `22.txt`, and so on.

## What you get

One row per ad: title, work mode, salary, any flags, a request ID and the cost. The flags tell you what the code threw out because it wasn't really in the ad:

- `SALARY_NOT_IN_TEXT`: the model invented a salary
- `SKILL_NOT_IN_TEXT`: the model listed a skill the ad never mentions
- `NOT_A_JOB_AD`: the text isn't a job ad, so there's no card

**The score** is the share of the ad's skills you have, plus 20 points if the level matches your target, capped at 100. Details are in `spec.md`.

Every step is logged to `logs/runs.jsonl`. To follow one ad, search the log for its request ID:


## Tests

```
python -m pytest -q
```

They run offline with a fake model, so no key and no cost.

## Docker

```
docker build -t jobcard .
docker run --rm -t --env-file .env -v "${PWD}/logs:/app/logs" jobcard --all
```

The key is passed in when the container starts, never baked into the image. (On Mac/Linux use `$(pwd)` instead of `${PWD}`.) GitHub Actions runs the tests on every push, and publishes the image if they pass.

## MCP server (optional)

`server/` lets MCP clients use JobCard as a tool. There's also a small command-line client:

```
pip install -r requirements-mcp.txt
python server/mcp_client.py tools
python server/mcp_client.py analyze 07
python server/mcp_client.py analyze-text my_ad.txt
```

It only accepts ads that exist in `ads/`, caps the size of pasted text, and never shows raw error messages.

## Good to know
A run of 20 ads costs about $0.003 with `gpt-4o-mini`.
