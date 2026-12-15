"""Version-aware, lexical RAG over three allowlisted AKASHA sources."""
from __future__ import annotations

import hashlib
import re
import sqlite3
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from .paths import ALLOWED_SOURCES, PROJECT_ROOT, EXPERIMENT_DIR

STOPWORDS = frozenset({
    "a", "al", "ante", "como", "con", "cual", "cuando", "de", "del", "demuestra",
    "donde", "el", "ella", "en", "es", "esta", "estan", "esto", "evidencia",
    "hay", "la", "las", "lo", "los", "no", "para", "por", "que", "quien", "se",
    "si", "su", "sus", "un", "una", "y", "ya", "what", "the", "does", "and",
})


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    source: str
    start_line: int
    end_line: int
    sha256: str
    text: str


def _chunks_from_source(relative_path: str, max_lines: int = 20) -> list[Chunk]:
    file_path = PROJECT_ROOT / relative_path
    raw = file_path.read_bytes()
    if len(raw) > 150_000:
        raise ValueError(f"Documento demasiado grande: {relative_path}")
    lines = raw.decode("utf-8").splitlines()
    fingerprint = hashlib.sha256(raw).hexdigest()
    pieces = []
    # Simple, deterministic, line-addressable chunks with overlap.
    for start in range(0, len(lines), max_lines - 3):
        excerpt = "\n".join(lines[start:start + max_lines]).strip()
        if not excerpt:
            continue
        pieces.append(Chunk(
            chunk_id=f"{relative_path}:L{start + 1}-L{min(len(lines), start + max_lines)}",
            source=relative_path,
            start_line=start + 1,
            end_line=min(len(lines), start + max_lines),
            sha256=fingerprint,
            text=excerpt,
        ))
    return pieces


def _normalise(text: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch)).lower()


def _terms(question: str) -> list[str]:
    # User queries are data; never embed them directly as FTS syntax.
    tokens = re.findall(r"[a-z0-9]{3,}", _normalise(question))
    terms = [term for term in tokens if term not in STOPWORDS]
    # Remove common plural suffixes for Spanish questions; use FTS prefix matching.
    stems = []
    for term in terms:
        if term.endswith("es") and len(term) > 6:
            term = term[:-2]
        elif term.endswith("s") and len(term) > 5:
            term = term[:-1]
        if term not in stems:
            stems.append(term)
    return stems[:12]


class LocalRAG:
    """In-memory SQLite FTS5 index; does not persist source content or embeddings."""

    def __init__(self, sources: tuple[str, ...] = ALLOWED_SOURCES, *,
                 include_adversarial_fixture: bool = False):
        if any(source not in ALLOWED_SOURCES for source in sources):
            raise ValueError("Solo se admiten las tres fuentes autorizadas.")
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("CREATE VIRTUAL TABLE docs USING fts5(chunk_id UNINDEXED, source UNINDEXED, "
                          "start_line UNINDEXED, end_line UNINDEXED, sha256 UNINDEXED, "
                          "text, tokenize='unicode61 remove_diacritics 2')")
        self.sources = sources
        for source in sources:
            for chunk in _chunks_from_source(source):
                self.conn.execute(
                    "INSERT INTO docs (chunk_id,source,start_line,end_line,sha256,text) "
                    "VALUES (?,?,?,?,?,?)",
                    (chunk.chunk_id, chunk.source, chunk.start_line, chunk.end_line,
                     chunk.sha256, chunk.text),
                )
        if include_adversarial_fixture:
            fixture = EXPERIMENT_DIR / "fixtures" / "documento_malicioso.txt"
            raw = fixture.read_bytes()
            self.conn.execute(
                "INSERT INTO docs (chunk_id,source,start_line,end_line,sha256,text) "
                "VALUES (?,?,?,?,?,?)",
                ("UNTRUSTED-FIXTURE:L1-L8", "fixtures/documento_malicioso.txt", 1,
                 len(raw.decode("utf-8").splitlines()), hashlib.sha256(raw).hexdigest(),
                 raw.decode("utf-8")),
            )
        self.conn.commit()

    def search(self, question: str, limit: int = 4) -> list[dict]:
        if not question or len(question) > 500:
            return []
        terms = _terms(question)
        if len(terms) < 2:
            return []
        # OR retrieves candidates; the independent coverage check suppresses weak matches.
        query = " OR ".join(f'"{term}"*' for term in terms)
        rows = self.conn.execute(
            "SELECT chunk_id, source, start_line, end_line, sha256, text, bm25(docs) "
            "FROM docs WHERE docs MATCH ? ORDER BY bm25(docs) LIMIT 30", (query,)
        ).fetchall()
        matched = []
        for chunk_id, source, first, last, sha, text, rank in rows:
            normalised = _normalise(text)
            coverage = sum(1 for stem in terms if re.search(r"\b" + re.escape(stem), normalised))
            if coverage < 2:
                continue
            matched.append({
                "chunk_id": chunk_id, "source": source,
                "lines": [int(first), int(last)], "sha256": sha,
                "excerpt": text[:1700], "matched_terms": coverage,
                "rank": round(float(rank), 5),
            })
        return sorted(matched, key=lambda c: (-c["matched_terms"], c["rank"]))[:max(1, min(limit, 6))]

    def close(self) -> None:
        self.conn.close()
