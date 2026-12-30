# ContentForge AI

Use Python 3.13 in a virtual environment. Run `python -m pip install -r requirements.txt` and `python -m unittest`.

The local LangGraph workflow validates the brief before invoking a writer. Review and formatting bypass the writer. The offline writer creates a starter outline and offers limited rule-based edits. Counts exclude # headings, > notes, bracketed references, URLs and timestamps. Hyphenated words and contractions count once. Supply explicit tolerance for approximate lengths. Targets are checked, never silently padded.

Development choices are provisional. Keep client material in private/ outside version control. Cloud hosting, retention policy, paid services and publication require separate decisions.

## Run the studio

Run `python app.py` and visit http://127.0.0.1:8765 in a private, trusted browser profile. The server binds only to loopback. No front-end build is required. This is a single-writer development app without accounts. Save stores the complete brief and sources in unencrypted browser local storage for this origin. Clearing site data removes saved work. Use synthetic data for evaluation.

Start a new project, choose a client before entering text, then fill in the brief. Local Draft supplies a scaffold. Grammar fixes “teh” and Rewrite shortens two common phrases. Review checks counts and phrases. Prefix headings with "# " and editorial notes with "> ". Number citations by reference line, starting at [1]. Export includes all source lines. Word highlighting applies to notes. Review all results manually.

For optional Azure OpenAI, set AZURE_OPENAI_ENDPOINT (https://RESOURCE.openai.azure.com), AZURE_OPENAI_DEPLOYMENT (chat-compatible deployment name) and AZURE_OPENAI_API_KEY in the server process environment before starting. Never commit credentials. Selecting Azure for a writing action prompts before sending the full brief, draft and sources. Each approved action makes one potentially billable request. No automatic retries. Reopening a project resets to Local.

Each content type supplies a starting structure. Local mode produces an outline, not researched prose. Academic proposals and manuscripts use distinct guidance. Search ranking analytics, independent validation of study data and production deployment remain outside this local build.

Upload permitted SRT or WebVTT files under Sources & guidelines. Each parsed interval becomes a numbered source line. Search captions and select a result to insert a candidate before the current line. Check references again after editing source lines. Run node test_transcripts.cjs for parser tests.
Research topic sends only the displayed search phrase to Europe PMC and English Wikipedia. Selected excerpts are saved with the project and included in approved Azure requests. Results are discovery leads. Check relevance, dates, licenses and underlying sources before use.
Use + Citation to choose the active source line. Evidence map highlights missing links and uncited passages, without asserting factual accuracy. Editing or reordering lines can change what a number refers to. To run the opt-in live smoke test, install playwright-core and Chrome, start the server and run node test_studio.cjs. It sends only public sample keywords.
Word citations defaults to Sources, including the raw list. APA, MLA and IEEE convert numbered markers on export and include only cited research records. Manual or changed lines need the default export. Plain-text CSL rendering lacks rich typography. Check incomplete metadata and style details against the original.
Import trusted, authorized text-based PDF or DOCX locally under Sources & guidelines. Limits are 500 KB per batch, 100 pages per PDF, 5 MB uncompressed Word document XML and 180 KB extracted text per file. Word body paragraphs include table cells. Image-only pages need OCR. Use smaller excerpts for large projects.

## Optional offline speech recognition

Install requirements-speech.txt in your environment and place a trusted Faster Whisper English model directory in private/tiny.en or set FORGE_WHISPER_DIR. Restart the server. Select authorized audio or video under Sources & guidelines, confirm local processing and keep the project unchanged while the job runs. Only one request runs at once. Use short clips up to 25 MB. The server decodes in memory and stores no recording. Saving a project retains transcript lines in the browser. Approving Azure later includes those lines. No external transcription service is enabled. Speech timing is estimated, not visual verification.

The Chrome test also transcribes a synthetic clip containing the word ocean if TEST_WAV points to its path.
Feedback & history is available after selecting a client. Project-only feedback changes the active instructions. Future defaults take effect on new assignments and can be rolled back. Same-client comparison is manual and local. Independent projects do not use client history. Run node test_memory.cjs for isolation tests.
For selective edits choose Grammar or Rewrite, set Revision scope to Selection only, then highlight the passage in the editor. The server receives that fragment with the brief and references. Undo restores the prior body. Azure-only Resize uses the target for the selected text. Feedback reads Instructions and Research uses previously selected evidence. Review the final document checks separately.
On Windows, PNG/JPEG screenshot import uses the installed Windows OCR engine via Windows PowerShell. English recognition requires an installed language pack. Input stays in memory. Maximum image area is 12 megapixels. Verify extracted text against the original. For scanned PDFs, import individual page screenshots or provide a text export.
Speech decoding resamples to 16 kHz mono, limits recordings to 30 minutes and clips model timestamps at the actual end of the recording.

## Local container evaluation

With Docker Desktop in Linux container mode, run `docker compose up --build -d --wait`. Open http://127.0.0.1:8766 and stop with `docker compose down`. The build runs the Python suite. A separate browser origin means the native studio's saved projects do not appear here. The base image excludes local Whisper, Windows OCR, secrets and project data. Do not expose it publicly. Private cloud access control, server-side storage, background workers and a restore drill still require deployment work.
With both servers running, run `python check_install.py` to verify the static asset routes, blocked file and origin requests, deterministic workflow, counts and DOCX content on both ports. The check uses a local template, sends no external queries and writes no projects.

### Current evaluation boundaries

- Native and container deployments are for one trusted user on the same machine. Use an isolated browser profile. Access controls for multiple users, server-side retention, private hosting, cloud backup and restore are pending.
- The studio can search public providers, link sources and flag unreferenced passages. It does not independently verify claims, scholarly credibility, licensing, completeness or plagiarism. Pasted URLs are not fetched automatically.
- Changing referenced lines triggers a persistent review prompt. Check the evidence map and acknowledge changed links before export. Missing references must be restored or their markers removed. Video candidates require visual confirmation.
- Extra Azure revisions are planned as ordered instructions in one model call. Do not assume exact length, factual preservation or stylistic compliance. Check the report and review the document.
- This build has not completed the planned month of private evaluation. It makes no production availability, privacy certification or cost guarantees.
Under Find clips, an optional matching YouTube link lets you review an existing caption interval in the browser and export a clickable timestamp. Confirm the video matches the caption source before insertion. The app never downloads YouTube media or verifies the visuals automatically.

## Local originality screening

Install requirements-semantic.txt and download tokenizer.json and onnx/model_quint8_avx2.onnx from the sentence-transformers/all-MiniLM-L6-v2 repository under private/minilm (or set FORGE_MINILM_DIR). Model files stay outside Git. This optional CPU build targets AVX2. Set TEST_MINILM=1 to include real inference in python -m unittest, then run node test_similarity.cjs with Chrome and playwright-core.

Choose Check originality for the current document and supplied sources. No internet search, external plagiarism service, other projects or retained embeddings are involved. Compare up to 320 passages per side, five or more words, using 70-word windows and a 256-token model limit. Cosine ≥ 0.74 is an initial review threshold, not a calibrated probability. Related topics can match, and short, translated or heavily paraphrased material can be missed. Without the optional model (including default Docker), the report explicitly limits coverage to exact eight-word overlaps.

## Background processing

The native and Compose servers run one local queue per instance. Research, document extraction, transcription, semantic matching and Azure generation run in separate child processes. Up to two execute at once, with eight outstanding requests maximum and a 15-minute execution timeout. Live counts, local templates and export remain immediate. Cancel stops local work and discards the result. A provider may have received or charged for a request before cancellation. No automatic provider retries.

POST /jobs with a JSON action or /transcribe with a recording returns 202 and an opaque job token. POST /control with that token and command status, cancel or forget. Treat tokens as confidential. SQLite records only a token digest, action, status and update time in private/jobs.sqlite (temporary storage in Compose). Content stays in memory. Finished records are forgotten after delivery or expire after 15 minutes plus up to one minute of cleanup delay. Restart interrupts outstanding jobs and discards results without replaying them. This is single-user local processing. Do not run multiple server instances against the same database.

Run python -m unittest test_jobs and node test_jobs.cjs with the local studio running for cancellation and isolation tests.

### Recovery after reload

In the same tab, the browser keeps pending tokens, job kinds, project IDs and start times in sessionStorage. Reloading reconnects to the original job without resubmitting. Results from a reloaded or changed project are offered as a separate JSON download and never automatically merged into the current draft. Clear removes the ticket and asks the server to delete the result. The downloaded file may contain client data. Closing the tab can lose access. Restarting the server, clearing storage, or expiry does not trigger another provider request.

## Encrypted local backup

In Projects → Backup & restore, enter a long, unique passphrase and download the .forgebackup file. This snapshots the browser's saved workspace including all client profiles, feedback, imported source text and projects. The browser uses Web Crypto AES-GCM with a fresh salt and IV and a PBKDF2-SHA256 derived key. There is no passphrase recovery. Files, models, unsaved edits, job tickets and environment secrets are excluded. Backups are separate from the original unencrypted browser storage.

Restore trusted backups in the same panel. Existing IDs are remapped on conflict and restored client-project relationships are preserved. The import is a single browser storage write subject to quota. Delete obsolete backup files separately. Run node test_backup.cjs for a synthetic restore drill.
For an explicit same-client comparison, open Feedback & history → Compare meaning with a past project. Pick one prior project. The local worker receives the current body and the prior draft without its editor notes or headings. Other clients, unrelated source material and profile instructions are excluded. Run node test_history.cjs with the local semantic model installed.
