"""Shared drafting structures for offline outlines and optional model prompts."""

SECTIONS = {
    "Blog": [
        ("Reader question", "Open with a problem the reader recognizes."),
        ("What the evidence says", "Explain a finding and cite its source line."),
        ("Try it yourself", "Give one practical example and its limits."),
        ("Takeaway", "Return to the opening question.")
    ],
    "Article": [
        ("Lead", "State the central issue and why it matters."),
        ("Context", "Introduce the relevant people, place and timeline."),
        ("Evidence", "Attribute claims to named sources and compare perspectives."),
        ("Outlook", "Distinguish established facts from open questions.")
    ],
    "SEO article": [
        ("Search intent", "Answer the reader's main query directly."),
        ("Practical guide", "Use descriptive headings and concrete examples without keyword stuffing."),
        ("Common questions", "Address follow-up questions using supporting sources."),
        ("Meta description", "Suggest a concise description. Do not claim search rankings or volume.")
    ],
    "Academic writing": [
        ("Research question", "Define the question, scope and type of academic work."),
        ("Literature synthesis", "Group supplied studies by theme, comparing methods and limitations."),
        ("Evidence gaps", "Identify missing data and distinguish proposals from observed outcomes."),
        ("Discussion", "Draw only conclusions supported by the supplied evidence.")
    ],
    "Short video script": [
        ("Hook", "Open with one spoken question and a visual cue."),
        ("Reveal", "Show a single concrete example. Keep the narration concise."),
        ("Closing beat", "Deliver the answer and suggest a final shot.")
    ]
}


def sections(brief):
    if brief.mode != "Academic writing":
        return SECTIONS.get(brief.mode, [])
    request = (brief.topic + " " + brief.instructions).lower()
    if "proposal" in request:
        return [("Research question","Define an answerable question."),
                ("Rationale","Cite the documented gap in existing work."),
                ("Proposed methods","Describe planned work in the future tense."),
                ("Limitations","Discuss feasibility and anticipated limitations.")]
    if "manuscript" in request:
        return [("Introduction","Summarize the supplied literature."),
                ("Methods","Describe only procedures documented by the user."),
                ("Results","Use supplied experimental data only. Mark missing data explicitly."),
                ("Discussion","Separate interpretation from reported observations.")]
    return SECTIONS[brief.mode]


def outline(brief):
    return "\n\n".join(f"# {heading}\n> {guide}" for heading,guide in sections(brief))
