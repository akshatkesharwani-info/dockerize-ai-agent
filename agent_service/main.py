import time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from agent import run_agent

app = FastAPI(title="AI Agent Service")

stats = {"requests": 0, "errors": 0, "total_ms": 0.0, "tool_counts": {}}
start_time = time.time()


class Question(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok", "uptime_seconds": round(time.time() - start_time, 1)}


@app.post("/ask")
def ask(body: Question):
    if body.question.strip() == "":
        stats["errors"] += 1
        raise HTTPException(status_code=400, detail="question is empty")
    if len(body.question) > 1000:
        stats["errors"] += 1
        raise HTTPException(status_code=413, detail="question is too long")
    t = time.time()
    result = run_agent(body.question)
    ms = (time.time() - t) * 1000
    stats["requests"] += 1
    stats["total_ms"] += ms
    stats["tool_counts"][result["tool"]] = stats["tool_counts"].get(result["tool"], 0) + 1
    result["latency_ms"] = round(ms, 1)
    return result


@app.get("/metrics")
def metrics():
    avg = 0.0
    if stats["requests"] > 0:
        avg = stats["total_ms"] / stats["requests"]
    return {"requests": stats["requests"], "errors": stats["errors"], "avg_latency_ms": round(avg, 1), "tool_counts": stats["tool_counts"]}
