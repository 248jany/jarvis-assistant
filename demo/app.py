"""Jarvis AI Assistant. Run: python app.py  (chat)  or  python app.py demo"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jarvis.memory import Memory
from jarvis.rag import NotesRAG
from jarvis.brain import Brain

def make_brain():
    base = os.path.dirname(os.path.abspath(__file__))
    return Brain(Memory(os.path.join(base, "memory.json")), NotesRAG(os.path.join(base, "notes")))

def demo():
    brain = make_brain()
    for msg in ["Hello", "Remember that my college project is ScamShield AI",
                "What do you remember?", "What is RAG?", "What is prompt injection?"]:
        print("You:", msg)
        print("Jarvis:", brain.reply(msg), "\n")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "demo":
        demo()
    else:
        brain = make_brain()
        print("Jarvis is ready. Type 'exit' to stop.")
        while True:
            msg = input("You: ").strip()
            if msg.lower() in ("exit", "quit"):
                print("Jarvis: Goodbye Janice.")
                break
            if msg:
                print("Jarvis:", brain.reply(msg))
