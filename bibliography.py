import re
from citeproc import CitationStylesStyle, CitationStylesBibliography, Citation, CitationItem, formatter
from citeproc.source.json import CiteProcJSON
from citeproc_styles import get_style_filepath

STYLES = {"APA": "apa", "MLA": "modern-language-association", "IEEE": "ieee"}


def record(key, item):
    data = {"id": key, "title": item["title"], "URL": item["url"],
            "type": "webpage" if item.get("journal") == "Wikipedia" else "article-journal"}
    if item.get("journal"):
        data["container-title"] = item["journal"]
    if item.get("people"):
        data["author"] = item["people"]
    elif item.get("authors"):
        data["author"] = [{"literal": item["authors"]}]
    if item.get("year", "").isdigit():
        data["issued"] = {"date-parts": [[int(item["year"])]]}
    if item.get("accessed"):
        data["accessed"] = {"date-parts": [list(map(int, item["accessed"].split("-")))]}
    if item["url"].startswith("https://doi.org/"):
        data["DOI"] = item["url"][16:]
    return data


def format_sources(brief, style, evidence):
    if style not in STYLES:
        raise ValueError("Unsupported citation style.")
    lines = brief.references.splitlines()
    pattern = re.compile(r"\[(\d{1,6})\]")
    ids = pattern.findall(brief.body)
    if not ids:
        raise ValueError("Insert numbered citations before choosing a formal style.")
    records = []
    for key in dict.fromkeys(ids):
        line = lines[int(key)-1] if 1 <= int(key) <= len(lines) else ""
        if not line or line not in evidence:
            raise ValueError(f"[{key}] needs research metadata. Use Sources for manual references.")
        records.append(record(key, evidence[line]))
    csl = CitationStylesStyle(get_style_filepath(STYLES[style]), validate=False)
    bib = CitationStylesBibliography(csl, CiteProcJSON(records), formatter.plain)
    citations = [Citation([CitationItem(key)]) for key in ids]
    for citation in citations:
        bib.register(citation)
    if style != "IEEE":
        bib.sort()
    rendered = iter(str(bib.cite(c, lambda item: None)) for c in citations)
    text = pattern.sub(lambda _: next(rendered), brief.body)
    return text, [str(entry) for entry in bib.bibliography()]
