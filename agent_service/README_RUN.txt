Build and run on your laptop (Docker Desktop must be running):

docker build -t ai-agent-service .
docker run -p 8000:8000 -e GROQ_API_KEY=your_key ai-agent-service

or with compose (copy .env.example to .env first):
docker compose up --build

Test:
curl http://localhost:8000/health
curl -X POST http://localhost:8000/ask -H "Content-Type: application/json" -d '{"question": "What is 12*(3+4)?"}'
