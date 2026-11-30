"""Source retrieval, lesson practice and optional grounded generation."""
from collections import Counter
from dataclasses import dataclass
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path
import re
from urllib.error import URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
SOURCES = {
    "website-chatbot": ["pages/visit.html", "pages/workshops.html", "pages/studio.html"],
}
STOP = set("""a an the is are was be it i you we my your our on of in to and or for
what when how which who why where does can could do did have would will me please
tell about there with at from this that by cedar house orbit build day python rule
rules explain example examples work works use using give get quiz practice enter only want need many much any event centre site also another should us day student students""".split())


@dataclass
class Passage:
    key: str
    title: str
    keywords: str
    text: str
    link: str


class SectionReader(HTMLParser):
    """Extract each source's titled, linkable sections."""
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.rows = []
        self.row = None
        self.field = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "section" and "id" in attrs:
            key = attrs["id"]
            self.row = Passage(key, "", attrs.get("data-keywords", ""), "", f"{self.path}#{key}")
        if self.row and tag in {"h2", "p"}:
            self.field = "title" if tag == "h2" else "text"

    def handle_data(self, data):
        if self.row and self.field:
            setattr(self.row, self.field, getattr(self.row, self.field) + data)

    def handle_endtag(self, tag):
        if tag in {"h2", "p"}:
            self.field = None
        if tag == "section" and self.row:
            self.rows.append(self.row)
            self.row = None


def load(project):
    rows = []
    for path in SOURCES[project]:
        parser = SectionReader(path)
        parser.feed((ROOT / project / path).read_text(encoding="utf-8"))
        rows.extend(parser.rows)
    return rows


def tokens(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word
            for word in words if word not in STOP}


def retrieve(question, rows):
    query = tokens(question)
    frequencies = Counter()
    fields = []
    for row in rows:
        labels = tokens(row.keywords + " " + row.title)
        vocabulary = labels | tokens(row.text)
        frequencies.update(vocabulary)
        fields.append((labels, vocabulary))
    ranked = []
    for row, (labels, vocabulary) in zip(rows, fields):
        overlap = query & vocabulary
        if not overlap or (not query & labels and len(overlap) < 2):
            continue
        if len(overlap) / len(query) < 0.25:
            continue
        score = sum(math.log1p(len(rows) / frequencies[t]) * (2 if t in labels else 1)
                    for t in overlap)
        ranked.append((score, row))
    ranked.sort(key=lambda item: -item[0])
    return ranked[0][1] if ranked else None


INDEX = {project: load(project) for project in SOURCES}
MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")


def explain(question, passage):
    system = ("Answer the student's question in at most three sentences using only the supplied passage. "
              "If the passage does not answer it, say so. Preserve numbers, deadlines and conditions.")
    payload = {"model": MODEL, "stream": False, "messages": [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps({"question": question, "passage": passage.text})}],
        "options": {"temperature": 0, "num_predict": 180}}
    request = Request("http://127.0.0.1:11434/api/chat", json.dumps(payload).encode(),
                      {"Content-Type": "application/json"})
    with urlopen(request, timeout=45) as response:
        content = json.load(response)["message"]["content"].strip()
    if not content:
        raise ValueError("Empty model response")
    return content


def answer(project, question, previous="", practice="", generate=False):
    rows = INDEX[project]
    by_key = {row.key: row for row in rows}
    topic = by_key.get(previous)
    lower = question.lower()
    found = retrieve(question, rows)
    def reply(text, row=None, active="", mode="Source lookup"):
        return {"answer": text, "mode": mode, "topic": row.key if row else "",
                "practice": active, "source": {"title": row.title, "url": row.link} if row else None}

    if not found and topic and re.fullmatch(r"(give me an example|example please|explain (that|it)|tell me more)[.!? ]*", lower):
        found = topic
    if not found:
        return reply("I couldn’t find that in my sources. Try one of the suggested questions or ask about a specific topic.")
    if generate:
        try:
            return reply(explain(question, found), found, mode=f"Local AI · {MODEL}")
        except (URLError, TimeoutError, ValueError, KeyError, OSError):
            return reply(found.text, found, mode="Local AI unavailable · source excerpt")
    return reply(found.text, found)
