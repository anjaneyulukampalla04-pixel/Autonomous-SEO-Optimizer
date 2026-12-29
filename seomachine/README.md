# Autonomous SEO Optimizer

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](data_sources/requirements.txt)
[![Tests](https://img.shields.io/badge/tests-29%20passed-brightgreen.svg)](#automated-tests)

Autonomous SEO Optimizer (SEO Machine) is an open-source workspace for researching, writing, scoring, and publishing long-form SEO content. It runs inside [Claude Code](https://claude.com/claude-code) and pairs slash-command workflows with Python analysis modules, optional analytics APIs, and a WordPress publisher.

Repository: [anjaneyulukampalla04-pixel/Autonomous-SEO-Optimizer](https://github.com/anjaneyulukampalla04-pixel/Autonomous-SEO-Optimizer)

This checkout keeps one project and documents it in place: architecture, install, deployment, a working local demo, automated tests, and a path for outside contributors.

## What you can do

- Research a topic, write a 2,000+ word article, rewrite an existing URL, and run a final optimization pass.
- Score drafts with search intent, keyword density, readability, content length, and a 0–100 SEO quality grade.
- Detect 13 SEO gap types, pull supporting passages from the web, and approve each change before it is written into the draft.
- Prioritize work from Google Analytics 4, Google Search Console, and DataForSEO when those credentials are configured.
- Publish to WordPress with Yoast metadata through the REST API.
- Apply 26 marketing skills for copy, CRO, email, pricing, schema, and audits.

## Screenshots and working demo

This project is a Claude Code workspace plus Python modules. It does not ship a separate web application. The images below are from a local run on 28 Dec 2026 against the sample article `output/podcast-ads-guide-2025.md` (5,290 words, keyword `podcast ads`).

### Analysis preview

The page in `docs/screenshots/analysis-preview.html` renders the real scores from `seo_quality_rater.py`, `readability_scorer.py`, `keyword_analyzer.py`, `search_intent_analyzer.py`, and `seo_gap_detector.py`.

![SEO quality, readability, keyword, and gap results for the sample article](docs/screenshots/analysis-overview.png)

Open the preview locally:

```bash
python -m http.server 8765 --directory docs
# http://127.0.0.1:8765/screenshots/analysis-preview.html
```

### Local demo transcript

The same run, including the test suite, as a terminal view:

![pytest 29 passed and the sample article scores](docs/screenshots/local-demo-terminal.png)

Reproduce it from the repository root:

```bash
pip install -r data_sources/requirements.txt
pip install pytest
python -m pytest tests -q

python -c "import sys; sys.path.insert(0, 'data_sources/modules'); from seo_quality_rater import rate_seo_quality; from readability_scorer import score_readability; from keyword_analyzer import analyze_keywords; from seo_gap_detector import detect_seo_gaps; t=open('output/podcast-ads-guide-2025.md',encoding='utf-8').read(); print(rate_seo_quality(t, meta_title='Podcast Ads: The Complete Guide to Monetizing Your Show', meta_description='Learn how podcast ads work, what they pay, and how to get sponsors.', primary_keyword='podcast ads')['overall_score']); print(score_readability(t)['overall_score']); print(analyze_keywords(t,'podcast ads')['primary_keyword']['density']); print(detect_seo_gaps(t, primary_keyword='podcast ads')['summary'])"
```

Results from that checkout:

| Check | Result |
| --- | --- |
| Tests | 29 passed in 12.22s (Python 3.13.7) |
| SEO quality | **93.8**, grade A (Excellent) |
| Category scores | Keywords 100, structure 100, content 95, meta 85, links 80 |
| Readability module | 55, grade F, Flesch–Kincaid 11.6, Flesch reading ease 43.5 |
| Keyword density | 2.02% (target 1.5%, slightly high); in H1 and the first 100 words; missing from the conclusion |
| Auto-RAG gaps | 3 total, 0 critical, 2 warnings, 1 suggestion |
| Search intent | Navigational when no SERP feature payload is supplied |

The two meta-length warnings disagree on the character count (quality rater: 89; gap detector: 67) because they measure the description differently. Both warnings agree the description is short of the 150–160 character target. That is a useful bug for a contributor to reconcile.

Inside Claude Code, the same article is produced with `/research`, `/write`, `/auto-fill`, and `/optimize`. A filled-in brand example lives in `examples/castos/`.

## Architecture

![SEO Machine architecture: Claude Code, commands, agents, context, Python modules, and optional APIs](docs/architecture.svg)

```mermaid
flowchart LR
  user[Claude Code user] --> commands[".claude/commands"]
  commands --> agents[".claude/agents"]
  agents --> context["context/ brand files"]
  commands --> pipeline["topics → research → drafts → published"]
  pipeline --> modules["data_sources/modules"]
  modules --> ga[GA4]
  modules --> gsc[Search Console]
  modules --> dfs[DataForSEO]
  modules --> wp[WordPress REST + Yoast]
  modules --> rag["Gap detector → web scraper → implementer"]
```

### Command and agent model

Commands in `.claude/commands/` own the workflow. Agents in `.claude/agents/` are specialist reviews. After `/write`, the SEO optimizer, meta creator, internal linker, and keyword mapper run automatically.

| Agent | Job |
| --- | --- |
| Content analyzer | Chains intent, keywords, length, readability, and the SEO score |
| SEO optimizer | On-page score from 0–100 with concrete fixes |
| Meta creator | Title and description options in the 50–60 and 150–160 character ranges |
| Internal linker | Anchor text and placement from `context/internal-links-map.md` |
| Keyword mapper | Density, placement, and cannibalization |
| Editor | Humanity and specificity pass |
| Performance | Analytics-backed priority queue |
| Headline generator | Headline variants and test ideas |
| CRO analyst / landing page optimizer | Above-the-fold, CTA, trust, and page score |

### Python analysis pipeline

Modules live in `data_sources/modules/`.

1. `search_intent_analyzer.py` classifies informational, navigational, transactional, and commercial intent.
2. `keyword_analyzer.py` measures density, stuffing risk, TF-IDF clusters, and section distribution.
3. `content_length_comparator.py` benchmarks length against SERP results when competitor data is available.
4. `readability_scorer.py` reports Flesch Reading Ease, grade level, fog, SMOG, passive voice, and sentence length.
5. `seo_quality_rater.py` weights content 20%, keywords 25%, meta 15%, structure 15%, links 15%, readability 10%.

`opportunity_scorer.py` ranks content work with eight factors: volume 25%, position 20%, intent 20%, competition 15%, cluster 10%, CTR 5%, freshness 5%, trend 5%.

Landing-page modules: `above_fold_analyzer.py`, `cta_analyzer.py`, `trust_signal_analyzer.py`, `landing_page_scorer.py`, `landing_performance.py`, `cro_checker.py`.

### Auto-RAG

`/auto-fill [file] [keyword]` runs three modules:

- `seo_gap_detector.py` finds 13 gap types: missing statistic, external link, meta title, weak meta title, missing meta description, weak meta description, internal link, keyword in H1, keyword in the intro, low keyword density, FAQ section, thin content, and image alt text.
- `web_rag_scraper.py` searches DuckDuckGo, fetches pages with BeautifulSoup, and ranks passages with TF-IDF. It rejects non-http URL schemes, strips script tags, and waits between requests.
- `auto_implementer.py` asks for `[A]ccept`, `[R]eject`, `[S]kip`, `[E]dit`, or `[*]All`, writes a `.bak` backup, and injects only approved markdown.

### Content folders

`topics/` → `research/` → `drafts/` → `review-required/` → `published/`

Rewrites go to `rewrites/`. Landing pages go to `landing-pages/`. Audits go to `audits/`. Repurposed posts go to `repurposed/`.

## Installation

### Prerequisites

- Python 3.12 or newer (3.13 was used for the demo above)
- [Claude Code](https://claude.com/claude-code) and an Anthropic account, for the slash-command workflows
- Optional: Docker, a WordPress site, Google Cloud credentials, and a DataForSEO account

### Local install

```bash
git clone https://github.com/anjaneyulukampalla04-pixel/Autonomous-SEO-Optimizer.git
cd Autonomous-SEO-Optimizer
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r data_sources/requirements.txt
pip install pytest
```

macOS and Linux:

```bash
source .venv/bin/activate
pip install -r data_sources/requirements.txt
pip install pytest
```

Open the folder in Claude Code:

```bash
claude
```

Dependencies cover the Analytics and Search Console clients, DataForSEO calls, pandas, scikit-learn, NLTK, textstat, BeautifulSoup, and Markdown.

### Brand context

Output quality follows the files in `context/`. Fill these before the first article. A complete podcast-hosting example is in `examples/castos/`.

| File | What to put in it |
| --- | --- |
| `context/brand-voice.md` | Voice pillars, tone, words to use and avoid |
| `context/writing-examples.md` | 3–5 full posts that already sound like the brand |
| `context/features.md` | Product facts the articles may mention |
| `context/internal-links-map.md` | URLs, topics, and preferred anchor text |
| `context/style-guide.md` | Grammar, capitalization, formatting |
| `context/target-keywords.md` | Clusters, intent, and current rankings |
| `context/competitor-analysis.md` | Competitors and the gaps you want to own |
| `context/seo-guidelines.md` | Length, density, links, and meta rules |

Copy `config/competitors.example.json` to `config/competitors.json` before running the SEO research scripts.

## Deployment

### Docker

The image is Python 3.12 with build tools for the scientific and XML packages. Compose mounts the content directories so drafts survive the container.

`docker-compose.yml` reads `data_sources/config/.env`. Create that file before the first build, even if the values are still placeholders.

```bash
cp .env.example data_sources/config/.env
docker compose build
docker compose run --rm seomachine python -m pytest tests -q
docker compose run --rm seomachine bash
```

Mounted paths: `context/`, `topics/`, `research/`, `drafts/`, `rewrites/`, `published/`, `output/`, `credentials/`, `.claude/`.

### Analytics credentials

Copy `.env.example` to `data_sources/config/.env` and fill only the integrations you use. Never commit that file or the JSON keys.

| Variable | Purpose |
| --- | --- |
| `GA4_PROPERTY_ID`, `GA4_CREDENTIALS_PATH` | GA4 Data API via a service account JSON in `credentials/` |
| `GSC_SITE_URL`, `GSC_CREDENTIALS_PATH` | Search Console property (include `https://` and a trailing slash) |
| `DATAFORSEO_LOGIN`, `DATAFORSEO_PASSWORD` | SERP, keyword, and competitor calls |
| `BLOG_PATH` | Path filter such as `/blog/` |
| `WP_URL`, `WP_USERNAME`, `WP_APP_PASSWORD` | WordPress application password |

Setup detail is in `data-sources-setup.md` and `data_sources/README.md`.

1. In Google Cloud, enable the Google Analytics Data API and the Search Console API.
2. Create a service account and download the JSON key into `credentials/`.
3. Grant that email Viewer on the GA4 property and user access in Search Console.
4. Create DataForSEO API credentials in the DataForSEO dashboard.

Research scripts, from the repository root:

```bash
python research_quick_wins.py
python research_competitor_gaps.py
python research_performance_matrix.py
python research_priorities_comprehensive.py
python research_serp_analysis.py
python research_topic_clusters.py
python research_trending.py
python seo_baseline_analysis.py
python seo_bofu_rankings.py
python seo_competitor_analysis.py
python test_dataforseo.py
```

On Windows, use `python`. On many Linux images the binary is `python3`.

### WordPress

Publishing uses the REST API plus a small MU-plugin that exposes Yoast fields.

1. Copy `wordpress/seo-machine-yoast-rest.php` into `wp-content/mu-plugins/` on the site.
2. Add the snippet in `wordpress/functions-snippet.php` to the theme `functions.php`, or load it from the MU-plugin.
3. Create an application password for the editor user and set `WP_URL`, `WP_USERNAME`, and `WP_APP_PASSWORD`.
4. In Claude Code, run `/publish-draft drafts/your-article.md`.

Full steps are in `wordpress/README.md`. Articles are stored as Markdown with WordPress block comments.

## Workflows

### New article

```text
/research content marketing strategies for B2B SaaS
/write content marketing strategies for B2B SaaS
/auto-fill drafts/content-marketing-strategies-YYYY-MM-DD.md content marketing
/optimize drafts/content-marketing-strategies-YYYY-MM-DD.md
/publish-draft drafts/content-marketing-strategies-YYYY-MM-DD.md
```

`/research` writes `research/brief-[topic]-[date].md` with keywords, the top competitors, gaps, an outline, internal links, and draft meta tags.

`/write` writes `drafts/[topic]-[date].md` at 2,000–3,000+ words and triggers the SEO, meta, linking, and keyword agents.

### Update an existing URL

```text
/analyze-existing https://yoursite.com/blog/marketing-guide
/rewrite marketing guide
/optimize rewrites/marketing-guide-rewrite-YYYY-MM-DD.md
```

`/analyze-existing` saves a 0–100 health report under `research/`. `/rewrite` keeps the sections that already work and writes the update to `rewrites/`.

### Commands

| Command | Result |
| --- | --- |
| `/research [topic]` | Research brief |
| `/write [topic]` | New article plus agent reports |
| `/article [topic]` | Shorter article path |
| `/rewrite [topic]` | Updated article |
| `/analyze-existing [url or file]` | Health score and rewrite brief |
| `/optimize [file]` | Publish-readiness report |
| `/auto-fill [file] [keyword]` | Interactive gap fill |
| `/scrub [file]` | Strip robotic phrasing and filler |
| `/performance-review` | Analytics priority report |
| `/priorities` | Opportunity matrix |
| `/publish-draft [file]` | WordPress draft with Yoast fields |
| `/cluster [topic]` | Pillar, supporting articles, and link map |
| `/repurpose [file]` | LinkedIn, Medium, Reddit, and Quora versions |
| `/content-calendar` | Editorial calendar |
| `/research-serp [keyword]` | SERP layout for one keyword |
| `/research-gaps` | Competitor content gaps |
| `/research-trending` | Rising topics |
| `/research-performance` | Pages that deserve an update |
| `/research-topics` | Topic clusters |
| `/research-ai-citations [topic]` | Where AI answers cite sources |
| `/landing-write [topic]` | Landing page |
| `/landing-audit [file]` | CRO audit |
| `/landing-research [topic]` | Positioning research |
| `/landing-competitor [url]` | One competitor page |
| `/landing-publish [file]` | Publish the landing page |

### Marketing skills

| Area | Skills |
| --- | --- |
| Copy | `/copywriting`, `/copy-editing` |
| CRO | `/page-cro`, `/form-cro`, `/signup-flow-cro`, `/onboarding-cro`, `/popup-cro`, `/paywall-upgrade-cro` |
| Strategy | `/content-strategy`, `/pricing-strategy`, `/launch-strategy`, `/marketing-ideas` |
| Channels | `/email-sequence`, `/social-content`, `/paid-ads` |
| SEO | `/seo-audit`, `/schema-markup`, `/programmatic-seo`, `/competitor-alternatives` |
| Measurement | `/analytics-tracking`, `/ab-test-setup` |
| Other | `/referral-program`, `/free-tool-strategy`, `/marketing-psychology` |

## Quality bar

Content:

- 2,000 words minimum, with 2,500–3,000 preferred for competitive topics
- A specific claim, example, or number in each major section
- Brand voice from `context/brand-voice.md`

SEO:

- Primary keyword density about 1–2%
- Keyword in the H1, the first 100 words, and 2–3 H2s
- 3–5 internal links and 2–3 external sources
- Meta title 50–60 characters, meta description 150–160 characters
- One H1, then H2s, then H3s

Readability:

- About an 8th–10th grade level
- Sentences around 15–20 words, paragraphs of 2–4 sentences
- A subheading every 300–400 words

## Automated tests

Tests live in `tests/` and do not call live APIs.

| File | Covers |
| --- | --- |
| `tests/test_auto_rag.py` | URL scheme checks, HTML sanitizing, passage ranking, gap detection, backup and injection |
| `tests/test_dataforseo_resilience.py` | DataForSEO client failure handling |
| `tests/test_google_analytics_compat.py` | GA4 client compatibility helpers |
| `tests/test_research_quick_wins_helpers.py` | Quick-win research helpers |

```bash
python -m pytest tests -v
```

Latest local run: **29 passed** in 12.22s on Python 3.13.7. Add or extend a test when you change a module under `data_sources/modules/` or a research script.

## Try it and report what breaks

Clone the repo, run the demo in [Screenshots and working demo](#screenshots-and-working-demo), then try one real topic with `/research` and `/write`.

If something fails, open an issue:

[https://github.com/anjaneyulukampalla04-pixel/Autonomous-SEO-Optimizer/issues](https://github.com/anjaneyulukampalla04-pixel/Autonomous-SEO-Optimizer/issues)

Useful reports include:

- The command or script you ran
- The file you passed in, with secrets removed
- What you expected and what happened
- OS, Python version, and Claude Code version
- Whether GA4, Search Console, DataForSEO, or WordPress was configured

Questions are welcome. Prefix the title with `Question:`. Feature ideas are welcome too, especially new commands, agents, context templates, and fixtures that cover a real failure.

## Contributing

Outside contributions are welcome. Fork the repository, branch, and open a pull request. The review checklist is in [CONTRIBUTING.md](CONTRIBUTING.md).

```bash
git clone https://github.com/<your-username>/Autonomous-SEO-Optimizer.git
cd Autonomous-SEO-Optimizer
git checkout -b fix/short-description
python -m pytest tests -q
git push -u origin fix/short-description
```

Please open an issue before large architecture changes, new required services, or workflow changes that break existing commands.

Good first contributions:

- Align the meta-description length check between `seo_quality_rater.py` and `seo_gap_detector.py`
- Add tests around a module that currently has none
- Improve a command file in `.claude/commands/` with a clearer output example
- Share a redacted `context/` example for an industry other than podcast hosting

By contributing, you agree that your work is licensed under the MIT License.

## Project layout

```text
.
├── .claude/
│   ├── commands/          # Slash-command workflows
│   ├── agents/            # Specialist reviewers
│   └── skills/            # Marketing skills
├── data_sources/
│   ├── modules/           # Scorers, APIs, Auto-RAG, WordPress publisher
│   ├── config/.env        # Local secrets (not committed)
│   └── requirements.txt
├── docs/
│   ├── architecture.svg
│   └── screenshots/       # Local demo images and HTML preview
├── config/competitors.example.json
├── context/               # Brand, SEO, and linking guidance
├── examples/castos/       # Filled-in context example
├── wordpress/             # Yoast REST MU-plugin
├── tests/
├── topics/ research/ drafts/ rewrites/ published/ output/
├── Dockerfile
├── docker-compose.yml
├── CONTRIBUTING.md
└── LICENSE
```

## Troubleshooting

**The article does not sound like the brand.** Add stricter rules to `context/brand-voice.md` and paste full posts into `context/writing-examples.md`. Point `/write` at those examples.

**Density is far from 1–2%.** Run `/optimize` or `analyze_keywords()` and move the primary keyword into the conclusion if it is missing there.

**Internal links are generic.** Refresh `context/internal-links-map.md` with real URLs grouped by cluster.

**Docker exits immediately.** `data_sources/config/.env` must exist before `docker compose build`, because Compose loads it as `env_file`.

**Analytics scripts fail.** Confirm the service-account email is on the GA4 property and the Search Console user list, and that `GSC_SITE_URL` matches the property string exactly.

**WordPress publish returns 401.** Use an application password, not the account password, and confirm the MU-plugin is in `wp-content/mu-plugins/`.

## Maintenance

- Weekly: add topic notes under `topics/` and fix stale URLs in `context/internal-links-map.md`.
- Monthly: add published URLs to the link map and note competitor moves in `context/competitor-analysis.md`.
- Quarterly: reread `context/seo-guidelines.md` against current search guidance and rerun `/performance-review`.

## License

[MIT](LICENSE). Copyright 2025 Castos (original development) and SEO Machine contributors.

Originally built for Castos with Claude Code, and maintained here as Autonomous SEO Optimizer so any team can research, draft, score, and publish long-form SEO content.

## Start here

1. Install the Python dependencies and run `python -m pytest tests -q`.
2. Fill in `context/brand-voice.md`, `context/features.md`, and `context/writing-examples.md`.
3. Open the folder in Claude Code and run `/research [your topic]`, then `/write [your topic]`.
4. If a step fails, [open an issue](https://github.com/anjaneyulukampalla04-pixel/Autonomous-SEO-Optimizer/issues) with the command and the error.
