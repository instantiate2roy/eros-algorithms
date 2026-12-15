import json
from pathlib import Path

''' 
    data/kb.json, found relative to this file so it loads from any working directory
'''
DEFAULT_KB_PATH = Path(__file__).resolve().parent.parent / "data" / "kb.json"


class KnowledgeBase:
    def __init__(self, path=DEFAULT_KB_PATH):
        self.path = Path(path)
        self.data = {}
 
    def load(self):
        with open(self.path, encoding="utf-8") as f:
            self.data = json.load(f)
        return self.data

    def __getitem__(self, key):
        return self.data[key]
