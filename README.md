# Jarvis AI Assistant

A personal AI assistant by Janice Johnson. Python, Ollama, LLMs and RAG.

Jarvis runs on your own computer. Your notes and memory stay private.

## What Jarvis can do

- Chat with you in the terminal
- Remember facts you tell it, and recall them later
- Answer questions from your own notes, with sources (RAG)
- Use a local LLM through Ollama for general questions
- Refuse to store secrets like passwords and OTPs

## How it works

1. You type a message.
2. The brain checks: is this a memory command?
3. If not, it searches your notes using RAG.
4. If Ollama is running, the local LLM writes the final answer using your memory and notes.
5. If Ollama is not running, Jarvis answers from your notes directly.

So Jarvis works with or without Ollama. With Ollama, it is smarter.

## Run it

```bash
python app.py demo
python app.py
python -m unittest discover -s tests -v
```

Try these:
- Remember that my college project is ScamShield AI
- What do you remember?
- What is RAG?
- What is prompt injection?

Add your own notes as text files in the notes folder.

## Use a local LLM (optional)

1. Install Ollama from ollama.com
2. Run: ollama pull llama3.2
3. Start Jarvis again. It will use the local model automatically.

## Project structure

- app.py - chat and demo
- jarvis/brain.py - decides how to answer
- jarvis/memory.py - memory with secret protection
- jarvis/rag.py - search over your notes
- notes/ - your documents
- tests/ - 4 tests

## Next steps

- Voice input and voice reply
- Embeddings and a vector database
- Web page interface
- Tools like calendar and reminders, with human approval

## About me

B.Tech AI and Data Science student. Portfolio: https://248jany.github.io/JaniceJohnson.portfolio/
LinkedIn: https://www.linkedin.com/in/janice-johnson-a3318a355
