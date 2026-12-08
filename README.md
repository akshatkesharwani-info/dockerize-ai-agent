# Dockerize an AI Agent

A small tool-using AI agent packaged as a FastAPI service with a health check, a metrics endpoint and a Dockerfile. The agent picks one of 3 tools (calculator, order status, word counter) with an LLM (`openai/gpt-oss-120b` on Groq), runs it, and answers. The service was started inside Colab and tested with real HTTP requests.

## Problem

An AI agent that only works inside a notebook cannot be used by anyone else. To ship it, it has to become a service with an API, a health check, a container recipe and a way to see how it behaves.

## What it builds

1. **The agent:** the LLM chooses a tool and its input as JSON. If the LLM call fails, the agent falls back to simple rules. The calculator reads math with Python's `ast` module (no `eval`), allows only `+ - * / **`, and rejects powers above 100.
2. **A FastAPI service:** `GET /health`, `POST /ask`, `GET /metrics`. It returns 400 for an empty question, 413 for a question over 1,000 characters, and 422 for a missing field.
3. **Docker files:** `Dockerfile` (slim base image, non-root user, health check), `.dockerignore`, `docker-compose.yml`, `.env.example` and run commands.
4. **Real tests:** the service is started in Colab and called with HTTP requests, plus direct tests of the calculator with dangerous input.

## Results (from the executed run)

| Check | Result |
|---|---|
| Test questions answered correctly (right tool and right content) | 7 of 7 |
| All test requests returned HTTP 200 | Yes |
| Calculator checks (4 good expressions, 4 dangerous ones) | 8 of 8 |
| Bad requests | empty question 400, 1,500-character question 413, missing field 422 |
| Dockerfile static checks | 8 of 8 passed |
| Docker image build | Not run (Colab has no Docker engine) |

| Question | Tool chosen | Answer |
|---|---|---|
| What is 12*(3+4)? | calculator | The result is 84 |
| Calculate 2^10 + 5 | calculator | The result is 1029 |
| Where is my order A101? | order_status | Order A101 is shipped, expected in 2 days. |
| Status of order a102 please | order_status | Order A102 is processing, expected in 5 days. |
| Check order A999 | order_status | Order A999 was not found. |
| Count the words in this: docker makes shipping software easier | word_counter | 5 words |
| Tell me a joke | none | Sorry, I can only do maths, order status and word counts. |

**The calculator checks:** `2^10 + 5` = 1029, `12*(3+4)` = 84, `10/4` = 2.5 and `-3 + 5` = 2 all returned the right value. `__import__('os').system('ls')`, `9**9**9`, `open('secret.txt')` and `2**5000` were all blocked in under 1 ms.

**Latency:** the first request took 8.2 seconds (the first LLM call). The other 6 test requests took 0.55 to 0.76 seconds. In a 30-request load test the average was 1,115 ms, the p95 was 2,724 ms and the maximum was 2,907 ms. Every request includes an LLM call to pick the tool. The service's own `/metrics` reported an average of 1,593.5 ms over its first 8 requests.

## A bug the first run found

In the first run of the notebook, all 7 test requests returned HTTP 200, but `Calculate 2^10 + 5` came back as "I could not calculate that safely". The LLM sent `^` for power and the calculator did not accept it. The first version only checked that the status code was 200, so it reported success anyway. The fix:

- the calculator now turns `^` into `**`
- it rejects powers above 100 (so `9**9**9` cannot hang the service)
- the test now checks the tool and the content of every answer, not only the status code
- a direct test of the calculator with good and dangerous input was added

## Project update checklist

- **Evaluation and accuracy:** 7 test questions checked for the right tool and the right content (7 of 7), 8 calculator checks, 3 bad-request checks and 8 Dockerfile checks.
- **Source citations for RAG responses:** not applicable, this project has no RAG part.
- **Cost and latency tracking:** latency is measured on every response (`latency_ms`) and in `/metrics`, with a 30-request load test. LLM cost is not tracked in this project.
- **Fallbacks when it does not know the answer:** if no tool fits, it answers "Sorry, I can only do maths, order status and word counts"; if the LLM call fails, it falls back to rule-based tool choice; unsafe or oversized input is rejected.

## STAR summary

- **Situation:** An AI agent that lived only in a notebook could not be used by other people or tested like a real service.
- **Task:** Turn it into an API service with a health check and metrics, and prepare a container recipe.
- **Action:** Built a 3-tool agent where an LLM picks the tool, a FastAPI service with `/health`, `/ask` and `/metrics`, a safe `ast`-based calculator, and a Dockerfile with a non-root user and a health check, then tested it with real HTTP requests, including bad input.
- **Result:** 7 of 7 test questions answered correctly, 8 of 8 calculator checks passed (dangerous input blocked in under 1 ms), bad requests returned 400, 413 and 422, a 30-request load test averaged 1.1 s with a p95 of 2.7 s, and the Dockerfile passed 8 of 8 static checks. A first-run bug (`2^10 + 5` failing while every request returned HTTP 200) was found and fixed.

## How to run

1. Open `dockerize_ai_agent_UPDATED.ipynb` in Google Colab.
2. Click Runtime > Run all.
3. Paste a free Groq API key when asked (https://console.groq.com), or press Enter to use rule-based tool choice.
4. The notebook creates the folder `agent_service` and tests it.

To build the image on your own computer (Docker Desktop must be running), put the files from `agent_service` in one folder and run:

```
docker build -t ai-agent-service .
docker run -p 8000:8000 -e GROQ_API_KEY=your_key ai-agent-service
```

## Files

| File | What it is |
|---|---|
| `dockerize_ai_agent_UPDATED.ipynb` | The Colab notebook with the full run |
| `requirements.txt` | Python packages |

## Limitations

- **The Docker image was not built.** Colab has no Docker engine, so only 8 static checks of the Dockerfile were run. It has not been tested as a running container.
- **The data is made up.** There are only 3 hard-coded orders (A101 to A103), so the order tool is a demo and not connected to a real system.
- **The rule-based fallback was not exercised in this run.** The LLM worked on every request, so the fallback path exists in the code but was not triggered here.
- **The dangerous-input test through the API was answered by the LLM, not the calculator.** The request containing `__import__` was routed to "none" by the LLM, so the calculator's own protection was tested directly instead (4 of 4 dangerous expressions blocked).
- **Latency includes a live LLM call,** and the first call was slow (8.2 seconds). The service keeps its metrics in memory, so they reset on restart.

## Skills

Python, FastAPI, Docker, Docker Compose, AI agents with tool calling, safe expression parsing, REST API testing, Groq API
