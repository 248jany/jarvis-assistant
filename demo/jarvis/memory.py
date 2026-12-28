"""Jarvis memory: saves facts the user asks it to remember.

Stored in a local JSON file. Private by default: memory stays on
the user's own computer and is never sent anywhere by this code.
"""
import json, os, re

class Memory:
    def __init__(self, path="memory.json"):
        self.path = path
        self.facts = []
        if os.path.exists(path):
            try:
                self.facts = json.load(open(path)).get("facts", [])
            except Exception:
                self.facts = []

    def remember(self, fact):
        fact = fact.strip()
        # Basic safety: never store secrets
        if re.search(r"(password|otp|pin|cvv|api[_ ]?key)\s*(is|:|=)", fact.lower()):
            return "I will not store secrets like passwords or OTPs. That keeps you safe."
        if fact and fact not in self.facts:
            self.facts.append(fact)
            json.dump({"facts": self.facts}, open(self.path, "w"), indent=2)
        return f"Saved to memory: {fact}"

    def recall(self, query=""):
        if not self.facts:
            return "My memory is empty. Tell me: remember that ..."
        if not query:
            return "Here is what I remember:\n" + "\n".join("- " + f for f in self.facts)
        words = set(re.findall(r"[a-z]+", query.lower()))
        hits = [f for f in self.facts if words & set(re.findall(r"[a-z]+", f.lower()))]
        return "\n".join("- " + f for f in hits) if hits else "I do not remember anything about that yet."

    def forget_all(self):
        self.facts = []
        if os.path.exists(self.path):
            os.remove(self.path)
        return "Memory cleared."
