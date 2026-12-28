"""Simple RAG over the user's own notes in the notes/ folder.

TF-IDF search, same idea as the Secure RAG project. Answers come
from the notes with a source name, never from guessing.
"""
import math, os, re
from collections import Counter

STOP = set("the a an is are was were to of in on for and or i you my me it this that what".split())

def tokens(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]

class NotesRAG:
    def __init__(self, folder="notes"):
        self.docs = {}
        if os.path.isdir(folder):
            for name in sorted(os.listdir(folder)):
                if name.endswith(".txt"):
                    self.docs[name] = open(os.path.join(folder, name), encoding="utf-8").read()
        self.idf = {}
        n = max(len(self.docs), 1)
        for text in self.docs.values():
            for w in set(tokens(text)):
                self.idf[w] = self.idf.get(w, 0) + 1
        for w in self.idf:
            self.idf[w] = math.log((n + 1) / (self.idf[w] + 1)) + 1

    def search(self, query, top=2):
        q = Counter(tokens(query))
        scored = []
        for name, text in self.docs.items():
            tf = Counter(tokens(text))
            score = sum(q[w] * tf.get(w, 0) * self.idf.get(w, 1) for w in q)
            if score > 0:
                scored.append((score, name, text))
        return sorted(scored, reverse=True)[:top]

    def answer(self, query):
        hits = self.search(query)
        if not hits:
            return None
        parts = []
        for _, name, text in hits:
            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
            qw = set(tokens(query))
            best = max(sentences, key=lambda s: len(qw & set(tokens(s))), default=text[:200])
            parts.append(f"{best} [source: {name}]")
        return " ".join(parts)
