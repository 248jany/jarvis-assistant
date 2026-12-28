import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from jarvis.memory import Memory
from jarvis.rag import NotesRAG
from jarvis.brain import Brain

class TestJarvis(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        notes = os.path.join(self.tmp, "notes"); os.makedirs(notes)
        open(os.path.join(notes, "ai.txt"), "w").write("RAG means Retrieval Augmented Generation. It searches documents first.")
        self.brain = Brain(Memory(os.path.join(self.tmp, "m.json")), NotesRAG(notes), use_ollama=False)
    def test_memory(self):
        self.brain.reply("Remember that my project is ScamShield")
        self.assertIn("ScamShield", self.brain.reply("What do you remember?"))
    def test_secret_not_stored(self):
        out = self.brain.reply("Remember that my password is abc123")
        self.assertIn("will not store", out)
    def test_rag_answer_has_source(self):
        self.assertIn("[source:", self.brain.reply("What is RAG?"))
    def test_unknown(self):
        self.assertIn("could not find", self.brain.reply("What is the capital of Mars?"))

if __name__ == "__main__":
    unittest.main()
