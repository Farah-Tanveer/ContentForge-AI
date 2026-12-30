import re
from typing import Literal, TypedDict
from pydantic import BaseModel, ConfigDict, Field
from langgraph.graph import StateGraph, START, END


class Brief(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str = Field(default="", max_length=500)
    mode: str = "YouTube script"
    audience: str = ""
    tone: str = "Conversational"
    length: str = ""
    instructions: str = ""
    references: str = ""
    required: str = ""
    banned: str = ""
    provider: Literal["Local", "Azure"] = "Local"
    consent: bool = False
    operation: Literal["Draft", "Review", "Grammar", "Rewrite", "Format",
                       "Resize", "Feedback", "Research"] = "Draft"
    body: str = Field(default="", max_length=100000)


class Block(BaseModel):
    kind: Literal["heading", "note", "text"]
    text: str


def parse(body):
    for line in body.splitlines():
        if line.startswith("# "):
            yield Block(kind="heading", text=line[2:])
        elif line.startswith("> "):
            yield Block(kind="note", text=line[2:])
        else:
            yield Block(kind="text", text=line)


def count(body):
    narration = " ".join(b.text for b in parse(body) if b.kind == "text")
    narration = re.sub(r"\[[^\]]*\]|\b\d{1,2}:\d\d(?::\d\d)?\b|https?://\S+", "", narration)
    return len(re.findall(r"\w+(?:[’'-]\w+)*", narration))


def bounds(value):
    match = re.fullmatch(r"(\d+)(?:\s*(-|–|±|\+/-)\s*(\d+))?", value)
    if not match:
        return
    n, op, m = match.groups()
    n, m = int(n), int(m or n)
    low, high = (n-m, n+m) if op in ("±", "+/-") else (n, m)
    if 0 < low <= high <= 50000:
        return low, high


def phrases(value):
    return {s.strip().casefold() for s in value.split(",") if s.strip()}


def questions(b):
    issues = []
    if b.mode == "Auto":
        modes = re.findall(r"\b(script|blog|article)\b", b.topic.lower())
        if len(set(modes)) != 1:
            issues.append("Select one content type.")
        else:
            b.mode = modes[0].title()
    if not b.topic.strip():
        issues.append("Add a topic.")
    if b.operation != "Draft" and not b.body:
        issues.append("Provide text to edit or review.")
    if b.length and not bounds(b.length):
        issues.append("Use 500, 450-550 or 500±50 (1 to 50,000 words).")
    if phrases(b.required) & phrases(b.banned):
        issues.append("Remove overlapping required and prohibited phrases.")
    for target in re.findall(r"(\d+)\s*words?\b", b.instructions):
        limits = bounds(b.length)
        if limits and not limits[0] <= int(target) <= limits[1]:
            issues.append("Resolve conflicting word targets.")
            break
    if b.operation in ("Resize", "Feedback", "Research") and b.provider != "Azure":
        issues.append("This revision requires an Azure deployment. Local templates cannot perform it.")
    if b.operation == "Resize" and not b.length:
        issues.append("Specify the target length for the text being revised.")
    if b.operation == "Feedback" and not b.instructions.strip():
        issues.append("Enter the feedback in Instructions.")
    if b.operation == "Research" and not b.references.strip():
        issues.append("Use Research topic to select supporting sources first.")
    if b.provider == "Azure" and not b.consent and b.operation not in ("Review", "Format"):
        issues.append("Approve this Azure request or switch to Local.")
    return issues


def review(b, body):
    n = count(body)
    issues = []
    limits = bounds(b.length)
    if limits and not limits[0] <= n <= limits[1]:
        issues.append(f"Count outside target ({b.length}).")
    for term in sorted(phrases(b.required)):
        if term not in body.casefold():
            issues.append(f"Missing phrase — {term}")
    for term in sorted(phrases(b.banned)):
        if term in body.casefold():
            issues.append(f"Prohibited phrase — {term}")
    return dict(words=n, warnings=issues)


def local(b):
    if b.operation == "Grammar":
        return re.sub(r"\bteh\b", "the", b.body)
    if b.operation == "Rewrite":
        return b.body.replace("in order to", "to").replace("due to the fact that", "because")
    audience = b.audience or "your audience"
    return (f"# Opening\nWhat comes to mind when you hear “{b.topic}”? "
            f"Let’s look at it through the eyes of {audience}.\n\n"
            f"# The story\n> Introduce one concrete example of {b.topic}.\n"
            "What changed, and why does it matter?\n> Add evidence and its source here.\n\n"
            "# Closing\nWhat would you try first?")


class State(TypedDict, total=False):
    brief: Brief
    questions: list[str]
    body: str
    report: dict


def workflow(model=local):
    graph = StateGraph(State)
    graph.add_node("intake", lambda s: {"questions": questions(s["brief"])})
    graph.add_node("write", lambda s: {"body": model(s["brief"])})
    graph.add_node("keep", lambda s: {"body": s["brief"].body})
    graph.add_node("check", lambda s: {"report": review(s["brief"], s["body"])})
    graph.add_edge(START, "intake")
    graph.add_conditional_edges("intake", lambda s: END if s["questions"] else
                                "keep" if s["brief"].operation in ("Review", "Format") else "write")
    for node in ("keep", "write"):
        graph.add_edge(node, "check")
    graph.add_edge("check", END)
    return graph.compile()

