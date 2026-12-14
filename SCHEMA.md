# Data schema

## Input

JSON root: `{ "posts": [] }` (fill with authorised data). Required fields are listed below; all text values must be strings, except optional values may be null or absent. No fake real-person sample records included.

| Post field | Type | Notes |
|---|---|---|
| post_url | string | HTTPS LinkedIn post URL, unique after canonicalisation |
| author | string | Supplied post author |
| date | string | ISO date YYYY-MM-DD, not in future |
| snippet | string | Supplied text used for phrase search |
| commenters | array | All authorised supplied commenter records; empty when none |

| Commenter field | Type | Notes |
|---|---|---|
| name | string | Required |
| profile_url | string | HTTPS LinkedIn individual profile URL |
| role | string | Optional current role |
| organisation | string | Optional organisation |
| location | string | Optional location |
| bio | string | Optional professional context |

CSV columns: `post_url,author,date,snippet,name,profile_url,role,organisation,location,bio`. Repeat post fields for every commenter row. No-comment rows leave all commenter fields blank. Import size cap: 8 MB HTTP payload, UI file cap 7 MB (JSON escaping may increase request size), 1,000 posts, 10,000 commenter rows. Text limits: 3,000 characters for snippet/bio, 2,000 URL, 300 for other fields, phrase 200. Fixture links use `example.invalid` and are accepted only from the bundled fixture loader.

## Output

JSON root contains phrase, mode, source notice, model, method, generated_at, selected posts, people, stats and warnings. Each unique person includes original fields, canonical profile_url, post_urls, profile_conflicts, score (0–100 or null), relevance, indicator, closest_target, positive_similarity, negative_similarity, explanation and rank. Posts retain original supplied commenter rows. CSV contains one record per unique person with provenance, AI result and pipe-separated source URLs; when no people exist, CSV has a header only and JSON still contains selected posts.

V4: `/api/discover` accepts `{mode: "snapshot"|"live", phrase: string}`; returns posts with `coverage`, `match_type`, and `date_basis`. Dates may be empty. `/api/run` also accepts these modes and `manual` with `posts` and `authorized: true`. The public source is not certified complete.


## V4 — Commenter analysis before ranking
Optional `comment_text` is preserved per source post (CSV column / JSON commenter field). Each unique profile retains all distinct supplied comments and post links. Ollama first compares each comment with a topic-specific reference and generic engagement reference using cosine similarity; the margin is transformed using 100/(1+exp(-10*margin)). The profile comment-topic score is the mean of available comment scores. Then the existing contrastive professional profile rank is computed independently: generic interest or a relevant comment alone cannot establish professional qualifications. Missing professional evidence leaves score and rank blank; missing comment text leaves comment-topic score blank. The analysis table includes every unique commenter, with evidence and comment details; the ranking table sorts assessed profiles. CSV and JSON include comment text, source, topic scores and analysis. Use only authorised records; avoid contact details.

Snapshot: six of the eleven existing commenters have newly added paraphrased comment summaries (not verbatim), sourced from the NAVNEET TOPTECH and Priya Degala public previews linked in the dataset; the remaining five have no supplied comment text. Four profiles have professional context, seven remain unassessed. Synthetic demo comments are explicitly fictional. The app does not automatically fetch comments from LinkedIn. Actual Ollama inference and live search require local testing.


## V5 — Commenter details during post discovery
Before running Ollama, each discovered post displays a table with Name, Profile URL, Role, Organisation, Location and Bio, one row per unique profile URL per post. Missing fields display Not available. Live discovery matches the existing partial snapshot or an optional authorised CSV/JSON upload by canonical post URL; uploaded records take precedence for matching posts. Select the file and confirm authorised use before clicking Find posts & commenters. No commenter records are sent to Tavily. Unmatched posts show an explicit no-records notice; add authorised details using the expandable editor. Six pipe-separated fields are accepted, plus optional seventh comment text. Duplicate comments can remain in separate editor lines; the preview shows one person per row. AI analysis and final ranking run separately; CSV export now includes bio. No automatic LinkedIn profile or comment retrieval is implemented.
