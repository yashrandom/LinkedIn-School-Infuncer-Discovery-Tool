# EDXSO — LinkedIn School Influencer Discovery Tool

**Version 5 | AI Intern Assignment | Python + Ollama + Keyless Web Search**

A local-first web application for finding relevant school-education posts, collecting available commenter records, analysing professional context with semantic AI and ranking potential school-network contacts. No paid AI API, API key or credit card is compulsory for the default project workflow.

> **Data access:** This is a working prototype for publicly indexed post discovery and analysis of supplied commenter records. It is not a LinkedIn scraper. Live search does not automatically retrieve every commenter or full LinkedIn profile. Public Snapshot mode uses previously collected, partial records, and Demo mode uses explicitly synthetic fixtures.

## Contents

1. [Project overview](#1-project-overview)
2. [Features and technology](#2-features-and-technology)
3. [System architecture and workflow](#3-system-architecture-and-workflow)
4. [System requirements](#4-system-requirements)
5. [Installation and setup](#5-installation-and-setup)
6. [How to use the application](#6-how-to-use-the-application)
7. [Commenter details and data import](#7-commenter-details-and-data-import)
8. [AI analysis and ranking](#8-ai-analysis-and-ranking)
9. [Results and exports](#9-results-and-exports)
10. [Project structure](#10-project-structure)
11. [Configuration and troubleshooting](#11-configuration-and-troubleshooting)
12. [Testing](#12-testing)
13. [Responsible data access and limitations](#13-responsible-data-access-and-limitations)
14. [Demo and submission guide](#14-demo-and-submission-guide)
15. [Future scope and references](#15-future-scope-and-references)

## 1. Project overview

### Problem statement

Finding useful professional connections in the K–12 school ecosystem involves searching for relevant posts, inspecting comments, reviewing professional profiles, identifying duplicates and deciding which contacts are most relevant. This manual process can take significant time.

EDXSO's assignment asks for an application that starts with a search phrase, discovers five recent LinkedIn posts, identifies the people commenting on those posts, analyses their professional backgrounds and ranks them with an explanation. The required demonstration phrase is `K12 B2B Sales` (business-to-business sales to schools from kindergarten through Class 12).

### Objective

Reduce the manual research effort through phrase-based discovery, structured commenter records, traceable data processing and local AI-based relevance scoring. The application prioritises school consultants and advisors, current or former school leaders, owners and trustees, education entrepreneurs, school-network professionals and people with evidence of working with school decision-makers.

### Scope of this implementation

The project implements automatic discovery of up to five indexed LinkedIn post links in Live Web Search mode, displays available commenter records during discovery, deduplicates profiles, analyses supplied comments separately from professional background, and produces ranked results. Complete automatic comment and profile extraction is not implemented; it needs an authorised data source. The assignment permits a clearly identified test dataset or supplied-data approach when direct retrieval is unavailable.

## 2. Features and technology

| Feature | Implementation |
|---|---|
| Phrase-based search | Tavily keyless web search, with manual and offline alternatives |
| Post discovery | Up to five links, author, date, snippet and source/coverage labels |
| Commenter preview | Name, profile URL, role, organisation, location and bio under each discovered post |
| Commenter editing | One person per line; optional comment text |
| Data matching | Canonical post URLs match prior snapshot or authorised imported records |
| Duplicate removal | Canonical profile URLs; source-post relationships retained |
| Comment analysis | Semantic relevance of supplied comments to the search topic |
| Professional ranking | Ollama EmbeddingGemma, contrastive cosine similarity and explanations |
| Export | CSV and JSON with profile details, scores and post traceability |
| Data protection | Local backend, local AI by default, authorised-use confirmation |

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3 and JavaScript |
| Backend | Python standard library: `http.server`, `urllib`, `json`, `csv`, `math` |
| Search | Tavily HTTPS Search API in keyless mode by default |
| AI runtime | Ollama |
| Embedding model | `embeddinggemma` |
| Data source | JSON fixtures, public snapshot, manual entries or CSV/JSON imports |
| Storage | In-memory/session processing; no database required |
| Tests | Python `unittest`, mocked external services |

No Flask, FastAPI, Node.js, npm or third-party Python package is required.

## 3. System architecture and workflow

```text
User / browser dashboard (HTML, CSS, JavaScript)
                  |
                  v
Local Python HTTP server (app.py)
                  |
      +-----------+-------------+
      |                         |
      v                         v
Post discovery / import       Supplied commenter records
(public_search.py)           (snapshot / CSV / JSON / editor)
      |                         |
      +-----------+-------------+
                  v
  Match posts and preview commenter details
                  |
                  v
  Validate and deduplicate profiles (engine.py)
                  |
                  v
  Local Ollama /api/embed (EmbeddingGemma)
                  |
                  v
  Comment relevance + professional relevance
                  |
                  v
  Ranked dashboard / CSV and JSON exports
```

The workflow follows the assignment's six stages: phrase input, post discovery, commenter extraction from available records, AI analysis, ranking and results. In V5, a commenter preview appears **before** AI analysis for Live Web Search, Public Snapshot and manual post discovery. The preview is not an AI prediction; it shows supplied records.

Backend endpoints:

| Endpoint | Function |
|---|---|
| `GET /` | Serve the local dashboard |
| `GET /api/status` | Check Ollama connectivity and whether the configured model is installed |
| `POST /api/discover` | Discover live or snapshot posts and attach matching records |
| `POST /api/run` | Validate selected data, analyse comments, rank profiles and return results |
| `GET /template.csv`, `GET /template.json` | Download input templates |

## 4. System requirements

- Windows 10/11, macOS or Linux with a modern web browser.
- Python 3.10 or newer. The project is designed to work with Python 3.14 without external Python libraries; Windows/Python 3.14 runtime verification is still required on the user's computer.
- Ollama installed, with the `embeddinggemma` model downloaded.
- Sufficient disk space and memory for Ollama and the model. A dedicated GPU is not required for the application; model speed depends on hardware.
- Internet for installing software, downloading the model and using live web search. Once installed, snapshot and synthetic demo ranking can run locally without internet. Opening original LinkedIn links requires internet and may require ordinary sign-in.

## 5. Installation and setup

### A. Windows — recommended

**Step 1: Extract the project.** Extract the entire ZIP, then open the `EDXSO_LinkedIn_V5` folder containing `app.py`. Do not run scripts inside the compressed ZIP preview.

**Step 2: Install Python.** Download from <https://www.python.org/downloads/> if needed. Open Command Prompt (CMD) and verify:

```cmd
py -3 --version
```

If `py` is unavailable, try `python --version`. On a machine with several Python versions, `py -3.14 --version` checks Python 3.14 specifically. Use a Python version of at least 3.10.

**Step 3: Install Ollama.** Download from <https://ollama.com/download/windows>, install it and open the Ollama application. Open a new CMD window and check:

```cmd
ollama --version
```

If Ollama is not already running, execute the following in a separate terminal and leave it open:

```cmd
ollama serve
```

If the command reports that port 11434 is already in use, Ollama may already be running; check the API instead of starting a second instance.

**Step 4: Download the embedding model.**

```cmd
ollama pull embeddinggemma
ollama list
```

The list should contain `embeddinggemma` (possibly shown as `embeddinggemma:latest`). Check the local API by opening <http://127.0.0.1:11434/api/tags> in your browser. It should return JSON containing the installed models.

**Step 5: Run the project.** Open the extracted project folder in VS Code, or open CMD in that folder. For example, navigate using `cd /d "C:\path\to\EDXSO_LinkedIn_V5"` (replace with your actual path). Then run:

```cmd
py -3 app.py
```

If you use the `python` command instead:

```cmd
python app.py
```

To explicitly use Python 3.14 if installed:

```cmd
py -3.14 app.py
```

Keep the server terminal open. The application normally opens a browser automatically; otherwise visit <http://127.0.0.1:8000>.

**Step 6: Check AI status.** Click **Refresh** at the top of the dashboard if needed. The expected status is `Ollama ready · embeddinggemma`. Start Ollama or download the model if the status is offline or missing.

### B. Windows — batch-file alternative

After installing Python and starting Ollama, double-click `setup_windows.bat` to check Python and download the model. Then double-click `run_windows.bat` to launch the dashboard. Both scripts pause on errors. If a window closes immediately, run the batch file from an already-open CMD to read the error.

No virtual environment or `pip install` is necessary. `requirements.txt` records the standard-library-only design and the external Ollama requirement.

### C. macOS / Linux

Install Python and Ollama using the official instructions for your platform. Ensure Ollama is running (use `ollama serve` in a separate terminal if necessary). From the extracted directory:

```bash
python3 --version
sh setup.sh
sh run.sh
```

Alternatively, `ollama pull embeddinggemma` followed by `python3 app.py` works. Open <http://127.0.0.1:8000>.

### D. Stop and restart

Press `Ctrl+C` in the Python server terminal to stop the project. Ollama can remain running. Start `app.py` again when needed. Results are not persisted by the application; export them first if required and permitted.

## 6. How to use the application

### Choose a data source

| Data source | Post discovery | Commenter records | Search key required? |
|---|---|---|---|
| Public snapshot — real LinkedIn links | Five stored links for `K12 B2B Sales` | 11 selected stored profiles; optional matching upload | No |
| Live web search — Tavily (no key required) | Up to five indexed links for any phrase | Matching snapshot/upload records or manual entry | No by default; provider limits apply |
| Browser search / manual links — no key | User adds up to five links | Manually supplied records | No |
| Demo — synthetic test fixtures | Exact phrase match against test data | Explicitly fictional fixtures | No |
| Import — authorised LinkedIn data | Exact phrase match against uploaded snippets | Supplied CSV/JSON records | No |

### A. Public Snapshot (recommended first demonstration)

1. Enter `K12 B2B Sales` in **Search phrase**.
2. Select **Public snapshot — real LinkedIn links**.
3. Click **Find posts & commenters**.
4. Review the post URLs, author labels, dates, snippets and coverage notes. Open original links manually to verify them if permitted.
5. View the six-column **Commenters** table below each post. The bundled snapshot contains five post links and 11 unique observed profile links. Four records contain some professional context and six have supplied paraphrased comment summaries. Seven profiles lack role, organisation and bio; they remain professionally unassessed unless more authorised context is supplied.
6. Expand **Add or edit authorised commenter records** to correct or supplement information. Confirm authorised use only if you have permission to process the records.
7. Click **Analyze commenters & rank**.
8. Review **03 / Commenter analysis** and **04 / AI-ranked commenters**. Use the relevance filter or expand **Why this rank?** to see evidence and source posts.
9. Click **Export CSV** or **Export JSON** if retaining the records is permitted.

The snapshot is a prior research sample dated 2026-12-14, not a fresh or exhaustive LinkedIn result. Some details and estimated dates remain unverified. If permission to use the bundled personal records is not established, demonstrate the same workflow with synthetic Demo mode instead.

### B. Live Web Search (no API key by default)

1. Enter `K12 B2B Sales` or another phrase.
2. Select **Live web search — Tavily (no key required)**.
3. If you have an authorised data file for the relevant posts, select it under **Optional: authorised commenter CSV / JSON (match during discovery)**, then confirm authorised use. Otherwise leave the upload empty.
4. Click **Find posts & commenters**. The application sends `site:linkedin.com/posts/` plus your phrase to Tavily, filters returned links, removes duplicate URLs and selects up to five results by estimated date.
5. Review the returned post details and commenter tables. An exact match is based on indexed text, not proof that the exact phrase appears in the original post body. Related results are labelled separately.
6. If the same canonical post URL is in the uploaded file or existing snapshot, associated commenter records are attached. Uploaded records take precedence. If there is no match, the app explicitly reports that no commenter records are available; this does **not** mean the post has no comments.
7. Add authorised commenter records in the editor where available, confirm authorised use and click **Analyze commenters & rank**. With no supplied commenters, the result will have no profiles to score.
8. Review the results and export if authorised.

Live search needs internet. The implementation uses `POST https://api.tavily.com/search` with the header `X-Tavily-Access-Mode: keyless` when `TAVILY_API_KEY` is unset. Keyless access is subject to the provider's terms, availability and rate limits. The project does not guarantee an unlimited free service or five results on every query. If live search fails, use the manual option or Public Snapshot; no purchase is required for those modes.

### C. Browser search / manual links

Choose **Browser search / manual links — no key**, click **Open phrase search in browser**, and select relevant posts using authorised access. Paste a valid HTTPS LinkedIn post URL, author/date if known and a short snippet, then click **Add post**. Repeat for up to five posts. Enter supplied commenter records under each post, confirm authorised use and run analysis. No automated LinkedIn browser access is performed by the app.

### D. Import or synthetic Demo

For **Import — authorised LinkedIn data**, select a CSV/JSON file, confirm authorised use, enter the phrase and click **Analyze commenters & rank**. This mode selects up to five newest supplied posts containing the exact phrase in their snippets and runs the workflow directly.

For **Demo — synthetic test fixtures**, enter `K12 B2B Sales`, then click **Analyze commenters & rank**. Synthetic profiles and `example.invalid` links are intentionally not real people or posts. This is useful for repeatable AI testing and public demonstration without personal data.

## 7. Commenter details and data import

Each post preview displays one row per unique supplied profile URL per post:

| Field | Meaning |
|---|---|
| Name | Person's supplied name |
| Profile URL | Clickable LinkedIn individual profile URL |
| Role | Supplied professional role |
| Organisation | Supplied employer or organisation |
| Location | Supplied professional location |
| Bio | Brief supplied professional background |

Missing fields show **Not available**. This display does not invent missing roles or enrich profiles from LinkedIn. Name and a valid profile URL are required for each real record before ranking; role, organisation, location, bio and comment text are optional.

### Manual editor format

Use one line per person; separate fields with a pipe (`|`). A seventh field is optional for comment text:

```text
name | profile URL | role | organisation | location | bio | comment text
```

Replace these field labels with actual authorised data before running the workflow. Leave unknown optional values empty while keeping the separators in place. Do not insert a literal pipe or newline inside an individual field. Repeated comments can be entered on separate lines with the same profile URL; the preview merges the person's row, while distinct supplied comments and source posts are retained for analysis.

### CSV import

Download the CSV template from the UI or open `data/import_template.csv`. The header is:

```csv
post_url,author,date,snippet,name,profile_url,role,organisation,location,bio,comment_text
```

Repeat identical post metadata for every associated commenter row. A post with no supplied commenter may leave all commenter fields blank. Quote values containing commas according to CSV rules. Use UTF-8 and dates in `YYYY-MM-DD` format (not future dates). Do not invent metadata. An imported post requires author, date and snippet; use manual mode for posts with unknown dates.

### JSON import

Download `data/import_template.json`. Its starting structure is `{"posts": []}`; populate the array with authorised post objects before import. Each post has `post_url`, `author`, `date`, `snippet` and a `commenters` array. Each commenter object has the six profile fields listed above (`profile_url` uses an underscore), plus optional `comment_text`. An empty commenters array is valid for a post. See [SCHEMA.md](SCHEMA.md) for complete field definitions and limits.

UI upload size is limited to 7 MB; the backend request limit is 8 MB. Import validation allows up to 1,000 posts and 10,000 commenter rows. Live matching requires the same canonical post URL, not merely a similar author or title.

## 8. AI analysis and ranking

### Why Ollama and EmbeddingGemma?

Ollama serves the pretrained EmbeddingGemma model locally. The model converts textual professional context into vectors (embeddings). Semantically similar descriptions may have similar vectors even when their wording differs. No model training or paid generative AI API is needed. The explanation is constructed by Python from the semantic comparison and supplied evidence, not generated by a separate chat LLM.

### A. Deduplication and traceability

The backend normalises LinkedIn URLs and groups commenters by canonical individual profile URL. A person appearing on multiple selected posts receives one final profile record with all associated post URLs. Distinct comment texts are retained per source post. Missing profile fields can be filled from another supplied record; conflicting values are flagged for review. The first selected nonempty value is kept.

### B. Comment-topic analysis

Each supplied comment is embedded along with a topic-specific reference and a generic engagement reference. Cosine similarity measures which reference is closer. The difference is transformed into a 0–100 score using the same logistic transformation described below. A profile's comment-topic score is the mean of its available comment scores. If no comment text is supplied, this score is unavailable.

Comment-topic relevance indicates textual engagement; it does not verify professional qualifications. A short expression of interest does not establish school-sector experience.

### C. Professional relevance

The algorithm embeds role, organisation and bio against positive reference descriptions (school consulting, leadership, education entrepreneurship/networking and school partnerships) and non-target descriptions (general sales without school evidence, unrelated technical work and insufficient context).

```text
cosine_similarity(A, B) = dot(A, B) / (norm(A) * norm(B))
margin = maximum_positive_similarity - maximum_negative_similarity
score = 100 / (1 + exp(-10 * margin))
```

The code normalises vectors first, so cosine similarity is the dot product of normalised vectors. The score is rounded to one decimal place. The professional ranking is independent of the comment-topic score; location and names are displayed but not used as relevance features.

| Professional score | Relevance band |
|---|---|
| 70–100 | High |
| 45 to below 70 | Medium |
| Below 45 | Low |
| No role, organisation or bio supplied | Unassessed; no score or rank |

The final table sorts assessed profiles from highest to lowest professional score. Unassessed profiles appear at the end. The explanation identifies the closest reference, similarity margin and available evidence. The score is a heuristic, not a probability or proof of decision-maker relationships. Even when a professional field exists, it can be incomplete or inaccurate; human review is necessary.

## 9. Results and exports

The results dashboard includes post count, commenter row count, unique profiles, high-relevance count, comments analysed and profiles scored. The analysis table lists every unique supplied commenter with comment evidence and professional assessment. The ranked table contains rank, profile link, role, organisation, location, relevance score, school-ecosystem indicator and source-post evidence.

**Export CSV** creates `edxso_<mode>_profiles.csv`, with one row per unique profile, bio, scores, explanation, source links and comment analysis. **Export JSON** creates `edxso_<mode>_results.json`, with selected posts, original supplied commenter rows, unique ranked profiles, model/method information, counts and warnings. Files are downloaded by the browser; the project does not create a permanent exports database. CSV contains only its header if no profiles exist; JSON still contains selected posts.

## 10. Project structure

```text
EDXSO_LinkedIn_V5/
├── app.py                       # Local HTTP server and API endpoints
├── engine.py                    # Validation, deduplication, Ollama and ranking
├── public_search.py             # Search, snapshot and commenter matching
├── static/
│   ├── index.html               # Dashboard layout
│   ├── style.css                # Dashboard styling
│   └── script.js                # UI, discovery, ranking and downloads
├── data/
│   ├── public_snapshot.json     # Partial previously researched records
│   ├── test_dataset.json        # Explicit synthetic test fixtures
│   ├── import_template.csv      # Authorised data input template
│   └── import_template.json     # JSON starter template
├── tests/
│   └── test_workflow.py          # Automated tests
├── README.md                    # This guide
├── TECHNICAL_NOTE.md            # Technical architecture and methodology
├── SCHEMA.md                    # Input/output schema
├── DEMO_SCRIPT.md               # Demonstration guide
├── TEST_REPORT.md               # Testing scope and limitations
├── requirements.txt            # No third-party Python packages
├── config.example.txt          # Optional environment settings
├── setup_windows.bat           # Windows model setup
├── run_windows.bat             # Windows launcher
├── setup.sh                    # macOS/Linux setup
├── run.sh                      # macOS/Linux launcher
└── .gitignore                  # Local/temporary file exclusions
```

## 11. Configuration and troubleshooting

The defaults are sufficient for normal use. `config.example.txt` is a reference, not an automatically loaded configuration file. Set environment variables in the terminal **before** starting `app.py`.

| Variable | Default | Purpose |
|---|---|---|
| `OLLAMA_MODEL` | `embeddinggemma` | Installed embedding model |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Ollama API address; keep local for privacy |
| `PORT` | `8000` | Local web server port |
| `NO_BROWSER` | unset | Set to `1` to disable automatic browser launch |
| `TAVILY_API_KEY` | unset | Optional provider key, not needed in default keyless mode |

For example, to use a different port in CMD:

```cmd
set "PORT=8001"
py -3 app.py
```

Open `http://127.0.0.1:8001`. PowerShell equivalent: `$env:PORT = '8001'` followed by `py -3 app.py`.

### Common problems

| Problem | Solution |
|---|---|
| Python not recognised | Install Python, reopen CMD and try `py -3 --version` or `python --version`. |
| `can't open file app.py` | Extract all files and navigate to the directory containing `app.py`. |
| Batch file closes | Run `setup_windows.bat` or `run_windows.bat` in an open CMD and read the error. |
| Ollama offline | Start the Ollama application or `ollama serve`; check `/api/tags` and click Refresh. |
| Model missing | Run `ollama pull embeddinggemma`, then `ollama list`; click Refresh. |
| Ollama port 11434 already in use | Check whether Ollama is already running before launching another instance. |
| Web port 8000 already in use | Stop the previous server or set `PORT=8001`. |
| Website not opening | Keep the Python terminal open and enter the correct localhost URL manually. |
| First analysis takes time | Model loading can be slower; inspect Ollama and Python terminals if a timeout occurs. |
| Tavily returns an access/quota error | Do not bypass limits. Switch to manual links, snapshot or Demo; an optional account key can be configured separately if permitted. |
| Live posts found but commenters empty | Search supplies links, not complete comments. Upload matching authorised records or enter them manually. |
| Profile is Unassessed | No role, organisation or bio is supplied; add verified authorised evidence or leave it unassessed. |
| Fewer than five results | Search index or dataset may have fewer matches; try another phrase or authorised data source. |
| CSV/JSON validation error | Check the template, required fields, HTTPS URLs, date format, UTF-8 and file size. |

If you want to ensure keyless mode in CMD, run `set "TAVILY_API_KEY="` before launching; in PowerShell use `Remove-Item Env:TAVILY_API_KEY -ErrorAction SilentlyContinue`. An optional key can be obtained from the Tavily dashboard, subject to current provider terms. Never put secrets into source files or a public repository.

## 12. Testing

From the project directory, run:

```cmd
py -3 -m unittest discover -s tests -v
```

Or use `python -m unittest discover -s tests -v` / `python3 -m unittest discover -s tests -v` as appropriate. The V5 test suite contains 25 automated tests covering validation, phrase search, post matching, deduplication, comment analysis, ranking and API/error handling. The external services are mocked; a passing test does not prove live Tavily search or actual Ollama model output. See [TEST_REPORT.md](TEST_REPORT.md) for the prior UI checks and testing limitations.

For local acceptance testing, start Ollama and the project, check status, run the synthetic demo, run the authorised public snapshot, try live search, inspect the commenter preview and confirm both downloads. Verify actual AI results against the supplied evidence and review missing/unassessed profiles.

## 13. Responsible data access and limitations

- The application never bypasses LinkedIn authentication, CAPTCHA, rate limits or access controls. It does not automatically fetch LinkedIn pages or profile details. Public visibility alone does not establish permission to collect, retain, export or redistribute personal information.
- The public snapshot is partial and previously collected. Some links may be inaccessible or require normal LinkedIn sign-in. Authors and dates in live search can be unconfirmed; estimated dates are derived from activity identifiers where possible. Related results may not contain the literal phrase in the original post.
- The live search service receives the query phrase, not uploaded commenter records. Professional and comment data go to the configured Ollama endpoint for analysis; keep this endpoint on your own computer. Avoid unnecessary personal information and contact details.
- Use only authorised records, verify accuracy, limit retention, and follow applicable data-protection obligations and provider terms. Exported files remain under user control.
- Do not publish `data/public_snapshot.json` or exported real personal records to a public GitHub repository without appropriate permission. Use synthetic Demo mode for public distribution, or replace/remove the snapshot with permission; if removed, Public Snapshot mode will no longer work until a permitted replacement is supplied. The existing `.gitignore` does not automatically exclude the bundled snapshot.
- The app is designed for localhost, not public multi-user hosting. No authentication/database or production deployment is provided. Actual live API access, real model inference and Windows execution must be checked locally.
- Complete authorised comment coverage, current profile enrichment and fresh exact-phrase post search remain production integration requirements. The prototype does not claim to meet these fully automatic retrieval requirements.

## 14. Demo and submission guide

EDXSO requests a working MVP, a GitHub repository with code/setup, a 5–10 minute demonstration and a short technical note. Local setup is accepted in place of a live deployed URL.

Suggested demo sequence (about 7–8 minutes):

| Time | Demonstration |
|---|---|
| 0:00–0:45 | Introduce the problem and target professionals |
| 0:45–1:30 | Show dashboard, local Ollama status and phrase input |
| 1:30–3:00 | Public Snapshot: five posts, six-column commenter previews and evidence |
| 3:00–4:30 | Analyse and rank; explain both AI scores and unassessed records |
| 4:30–6:00 | Live Web Search: actual results or show the quota error/fallback; explain commenter matching and import |
| 6:00–7:00 | Export CSV/JSON and inspect traceability |
| 7:00–8:00 | Explain architecture, privacy and limitations |

Use [DEMO_SCRIPT.md](DEMO_SCRIPT.md) as a speaking or screen-recording guide. The separately supplied muted demo video uses the V5 dashboard, stored snapshot data, replayed live search and simulated Ollama responses; it is not evidence of a successful live search or real model run. Record an actual local run where available, and label simulated responses clearly.

Before uploading to GitHub, remove unauthorised personal records and secrets. Create a repository and follow GitHub's instructions to push the cleaned project files; keep this README at the repository root. Submit the repository link, the demonstration video and [TECHNICAL_NOTE.md](TECHNICAL_NOTE.md). Do not represent partial supplied data as a complete LinkedIn extraction.

## 15. Future scope and references

Future improvements include integrating a licensed/authorised commenter provider, improving post date and exact-phrase verification, supporting permitted profile enrichment, calibrating scores against labelled examples, adding safe retention controls and integrating a CRM. Any production integration must comply with the provider's terms and applicable privacy requirements.

References and setup resources (check the providers for current availability and terms):

- Assignment: *EDXSO AI Intern Assignment: LinkedIn School Influencer Discovery Tool* (provided brief).
- Python: <https://docs.python.org/3/>
- Ollama: <https://ollama.com/download> and <https://docs.ollama.com/api/embed>
- EmbeddingGemma: <https://ollama.com/library/embeddinggemma>
- Tavily keyless documentation: <https://docs.tavily.com/documentation/keyless>
- LinkedIn official API access reference: <https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/network-update-social-actions>
- GitHub: <https://docs.github.com/>

---

**Conclusion:** EDXSO V5 combines post discovery, structured commenter information, source traceability and local semantic AI in one dashboard. It helps prioritise available school-ecosystem records while making data-access limits and missing evidence explicit.
