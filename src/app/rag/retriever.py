import re
from collections import defaultdict
from threading import Lock

from rank_bm25 import BM25Plus

RETRIEVE_LIMIT = 10
SEARCH_LIMIT = 20  # taken from each search before merging
RANK_CONSTANT = 60  # usual value for reciprocal rank fusion


def getWords(text):
    return re.findall(r"\w+", text.lower())


class HybridRetriever:
    """Finds chunks by meaning (RagDB) and by keywords (BM25), then merges both."""

    def __init__(self, store):
        self.store = store
        self.lock = Lock()  # requests run on several threads
        self.version = None
        self.chunks, self.words, self.bm25 = [], [], None

    def keywordIndex(self):
        """Return the keyword index, rebuilding it if the stored chunks changed."""
        with self.lock:
            version = self.store.version  # read first, so a change while building isn't missed
            if version != self.version:
                self.chunks = self.store.allChunks()
                words = [getWords(chunk.page_content) for chunk in self.chunks]
                self.words = [set(row) for row in words]
                self.bm25 = BM25Plus(words) if any(words) else None
                self.version = version
            return self.chunks, self.words, self.bm25

    def keywordSearch(self, question, limit):
        chunks, words, bm25 = self.keywordIndex()
        asked = getWords(question)
        if bm25 is None or not asked:
            return []
        scores = bm25.get_scores(asked)
        # BM25Plus scores every chunk, so keep only those that contain an asked word
        matches = [i for i in range(len(chunks)) if not words[i].isdisjoint(asked)]
        matches.sort(key=lambda i: scores[i], reverse=True)
        return [chunks[i] for i in matches[:limit]]

    def retrieve(self, question, limit=RETRIEVE_LIMIT):
        """Return the best chunks of both searches. Identical texts are returned once."""
        scores, found = defaultdict(float), {}
        for results in (
            self.store.search(question, SEARCH_LIMIT),
            self.keywordSearch(question, SEARCH_LIMIT),
        ):
            unique = {}
            for chunk in results:
                unique.setdefault(chunk.page_content, chunk)
            for rank, (text, chunk) in enumerate(unique.items(), start=1):
                scores[text] += 1 / (RANK_CONSTANT + rank)
                found.setdefault(text, chunk)

        best = sorted(scores, key=scores.get, reverse=True)[:limit]
        return [found[text] for text in best]
