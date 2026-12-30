import re
from modes import outline, sections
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
    extra_edits: list[Literal["Grammar","Resize","Feedback","Research","Rewrite"]] = Field(default_factory=list)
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
    match = re.fullmatch(r"(\d{1,6})(?:\s*(-|–|±|\+/-)\s*(\d{1,6}))?", value)
    if not match:
        return
    n, op, m = match.groups()
    n, m = int(n), int(m or n)
    low, high = (n-m, n+m) if op in ("±", "+/-") else (n, m)
    if 0 < low <= high <= 50000:
        return low, high


def phrases(value):
    return {s.strip().casefold() for s in value.split(",") if s.strip()}


def plan(b):
    if b.operation in ("Review","Format","Draft"):
        return [b.operation]
    requested = {b.operation, *b.extra_edits}
    return [op for op in ("Research","Feedback","Rewrite","Resize","Grammar") if op in requested]


def questions(b):
    issues = []
    steps = plan(b)
    if b.mode == "Auto":
        modes = re.findall(r"\b(script|blog|article)\b", b.topic.lower())
        if len(set(modes)) != 1:
            issues.append("Select one content type.")
        else:
            b.mode = modes[0].title()
    if not b.topic.strip():
        issues.append("Add a topic.")
    if b.operation == "Draft" and "script" in b.mode.lower():
        if not b.audience.strip():
            issues.append("Specify the intended audience.")
        if not b.length.strip():
            issues.append("Set a narration target or range.")
    if set(steps).intersection(("Draft", "Research", "Rewrite", "Feedback")):
        request = b.topic + " " + b.instructions
        if b.mode == "Academic writing" and re.search(
                r"\b(results?|findings|experiment|manuscript)\b", request, re.I
        ) and not b.references.strip():
            issues.append("Supply study data or request an outline without empirical claims.")
        if any(re.fullmatch(r"https?://(?:www\.|m\.)?(?:youtube\.com|youtu\.be)/\S+",
                            line.strip(), re.I) for line in b.references.splitlines()):
            issues.append("A video URL alone is inaccessible. Replace it with permitted captions or remove it to continue independently.")
        if re.search(r"\b(?:no|avoid|without)\s+bold\b", b.instructions, re.I) and re.search(
                r"\b(?:use|require|apply)\s+bold\b", b.instructions, re.I):
            issues.append("Choose either bold or plain text and remove the conflicting instruction.")
    if b.operation != "Draft" and not b.body:
        issues.append("Provide text to edit or review.")
    if b.length and not bounds(b.length):
        issues.append("Use 500, 450-550 or 500±50 (1 to 50,000 words).")
    if phrases(b.required) & phrases(b.banned):
        issues.append("Remove overlapping required and prohibited phrases.")
    targets = re.findall(r"(?<![-–\d])(\d{1,6})\s*words?\b", b.instructions, re.I)
    if len(set(targets)) > 1:
        issues.append("Choose one word target or specify a range in Word target.")
    for target in targets:
        limits = bounds(b.length)
        if limits and not limits[0] <= int(target) <= limits[1]:
            issues.append("Resolve conflicting word targets.")
            break
    if (len(steps)>1 or set(steps).intersection(("Resize","Feedback","Research"))) and b.provider != "Azure":
        issues.append("This revision requires an Azure deployment. Local templates cannot perform it.")
    if "Resize" in steps and not b.length:
        issues.append("Specify the target length for the text being revised.")
    if "Feedback" in steps and not b.instructions.strip():
        issues.append("Enter the feedback in Instructions.")
    if "Research" in steps and not b.references.strip():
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
    if sections(b):
        return outline(b)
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

