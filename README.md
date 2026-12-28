# Jarvis AI Assistant

A secure personal AI agent by Janice Johnson.
Python, FastAPI, Ollama, LLMs, memory and RAG.

Jarvis is not only a chatbot. It can decide, use tools, remember,
and ask for human approval before risky actions.

## Two ways to run

### 1. Simple demo (no setup)

```bash
cd demo
python app.py demo
python app.py
```

Chat, memory and answers from your notes. Works without Ollama.
With Ollama running, it uses a local LLM automatically.

### 2. Full backend (the real Jarvis)

```bash
cd backend
pip install -r requirements.txt
ollama pull qwen2.5:3b
uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000/docs

## How the backend works

1. FastAPI receives your message. API authentication and rate limiting check it first.
2. The agent searches memory for relevant past context.
3. The local LLM (Ollama, qwen2.5:3b) decides: reply, or use a tool.
4. If a tool is needed, the executor checks permissions.
5. Risky tools need human approval before they run.
6. Every action is written to an audit log.
7. The reply and conversation are saved to memory.

## Security built in

- Human approval for risky tool actions
- Permission engine and tool allowlist
- Audit logs with integrity checks
- Memory isolation per user
- API authentication and rate limiting
- Protection tested against approval bypass, replay, memory poisoning and prompt injection

## Project structure

- backend/app/agents - agent decision logic
- backend/app/memory - memory store and search
- backend/app/tools - tool registry
- backend/app/execution - safe tool executor
- backend/app/security - approval, audit, permissions, API auth
- backend/app/llm - Ollama and Claude providers
- backend/app/database - PostgreSQL memory storage
- demo - simple chat version anyone can run

## Safety note

Never commit .env files, secret keys or memory.json.
They are blocked in .gitignore.

## About me

B.Tech AI and Data Science student.
Portfolio: https://248jany.github.io/JaniceJohnson.portfolio/
LinkedIn: https://www.linkedin.com/in/janice-johnson-a3318a355
