"""Jarvis brain: decides how to answer.

Order: memory command, then notes (RAG), then local LLM via
Ollama if it is running, then a helpful fallback. This means
Jarvis works even without Ollama, and gets smarter with it.
"""
import json, urllib.request

def ask_ollama(prompt, model="qwen2.5:3b", timeout=120):
    try:
        req = urllib.request.Request(
            "http://localhost:11434/api/generate",
            data=json.dumps({"model": model, "prompt": prompt, "stream": False}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r).get("response", "").strip() or None
    except Exception:
        return None

class Brain:
    def __init__(self, memory, rag, use_ollama=True):
        self.memory, self.rag, self.use_ollama = memory, rag, use_ollama

    def reply(self, text):
        low = text.lower().strip()
        if low.startswith("remember that "):
            return self.memory.remember(text[14:])
        if low.startswith("remember "):
            return self.memory.remember(text[9:])
        if "what do you remember" in low or low == "recall":
            return self.memory.recall()
        if low.startswith("forget everything"):
            return self.memory.forget_all()
        if low in ("hi", "hello", "hey"):
            return "Hello Janice. I am Jarvis. Ask me about your notes, or tell me to remember something."
        if "your name" in low:
            return "I am Jarvis, your personal AI assistant."
        # RAG: answer from notes first, with sources
        note_answer = self.rag.answer(text)
        memory_context = self.memory.recall(text)
        if self.use_ollama:
            prompt = ("You are Jarvis, a helpful personal assistant. Answer in simple words. "
                      "Use this context if useful.\nMemory:\n" + memory_context +
                      "\nNotes:\n" + (note_answer or "none") + "\nUser: " + text + "\nJarvis:")
            llm = ask_ollama(prompt)
            if llm:
                return llm
        if note_answer:
            return note_answer
        return ("I could not find that in your notes. Add a text file to the notes folder, "
                "or install Ollama and run: ollama pull qwen2.5:3b . Then I can answer general questions too.")
