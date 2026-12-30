"""Public search adapters. Only the explicit search phrase leaves the machine."""
import html
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from urllib.parse import quote

import httpx
from pydantic import BaseModel, Field, ConfigDict


class Search(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    query: str = Field(min_length=2, max_length=180)


def clean(text):
    return " ".join(html.unescape(re.sub("<[^>]+>", " ", text or "")).split())


def article(title, url, content, authors="", year="", journal=""):
    return dict(title=clean(title), url=url, excerpt=clean(content)[:650],
                authors=clean(authors), year=clean(year), journal=clean(journal),
                accessed=date.today().isoformat())


def wikipedia(query):
    data = fetch("https://en.wikipedia.org/w/api.php", action="query", generator="search",
                 gsrsearch=query, gsrlimit=4, prop="extracts", exintro=1,
                 explaintext=1, exlimit=4, formatversion=2)
    if "error" in data:
        raise ValueError()
    for p in sorted(data.get("query", {}).get("pages", []), key=lambda p: p["index"]):
        yield article(p["title"], f'https://en.wikipedia.org/?curid={int(p["pageid"])}',
                      p.get("extract"), "Wikipedia contributors", journal="Wikipedia")


def europe_pmc(query):
    data = fetch("https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                 query=query, resultType="core", pageSize=5)
    for p in data["resultList"]["result"]:
        doi = p.get("doi")
        url = ("https://doi.org/" + quote(doi) if doi else
               "https://europepmc.org/article/" + quote(p["source"]) + "/" + quote(p["id"]))
        item = article(p["title"], url, p.get("abstractText"), p.get("authorString"),
                      p.get("pubYear"), p.get("journalInfo", {}).get("journal", {}).get("title"))
        item["people"] = [dict(family=a["lastName"], given=a.get("firstName") or a.get("initials") or "")
                          if a.get("lastName") else dict(literal=a["collectiveName"])
                          for a in p.get("authorList", {}).get("author", [])
                          if a.get("lastName") or a.get("collectiveName")]
        yield item


def fetch(url, **params):
    headers = {"User-Agent": "ContentForge/0.1 (https://github.com/Farah-Tanveer/ContentForge-AI)"}
    response = httpx.get(url, params=dict(format="json", **params), headers=headers, timeout=15)
    response.raise_for_status()
    return response.json()


def research(search):
    sources, warnings = {}, []
    with ThreadPoolExecutor(max_workers=2) as pool:
        requests = {name: pool.submit(lambda fn: list(fn(search.query)), fn)
                    for name, fn in [("Europe PMC", europe_pmc), ("Wikipedia", wikipedia)]}
        for name, future in requests.items():
            try:
                for record in future.result():
                    if record["title"] and record["excerpt"]:
                        sources.setdefault(record["url"], record)
            except (httpx.HTTPError, KeyError, ValueError, TypeError, AttributeError):
                warnings.append(name + " unavailable. Retry later.")
    return {"sources": list(sources.values()), "warnings": warnings}
