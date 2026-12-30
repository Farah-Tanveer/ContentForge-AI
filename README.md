# ContentForge AI

Use Python 3.13 in a virtual environment. Run `python -m pip install -r requirements.txt` and `python -m unittest`.

The local LangGraph workflow validates the brief before invoking a writer. Review and formatting bypass the writer. The offline writer creates a starter outline and offers limited rule-based edits. Counts exclude # headings, > notes, bracketed references, URLs and timestamps. Hyphenated words and contractions count once. Supply explicit tolerance for approximate lengths. Targets are checked, never silently padded.

Development choices are provisional. Keep client material in private/ outside version control. Cloud hosting, retention policy, paid services and publication require separate decisions.
