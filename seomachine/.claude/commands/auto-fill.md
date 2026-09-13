# Auto-Fill Command

Use this command to automatically detect SEO gaps in a draft article, web-scrape data to fill those gaps, and interactively implement approved changes.

## Usage
`/auto-fill [draft file] [primary keyword]`

## What This Command Does
1. Scans the draft for all missing SEO elements (stats, links, meta data, keywords, FAQ)
2. Web-scrapes relevant data from the internet using DuckDuckGo + BeautifulSoup Auto-RAG
3. Presents each proposed change to the user for manual approval
4. Automatically injects approved changes into the draft
5. Creates a backup and detailed change log

## Process

### Step 1: Gap Detection
The command first runs the **SEO Gap Detector** which scans the draft for:
- **MISSING_STATISTIC**: Vague claims without data (e.g., "many users report...")
- **MISSING_EXTERNAL_LINK**: Fewer than 2 authoritative external links
- **MISSING_META_TITLE / MISSING_META_DESCRIPTION**: Missing or weak meta elements
- **MISSING_INTERNAL_LINK**: Fewer than 3 internal links
- **MISSING_ALT_TEXT**: Images without alt text
- **MISSING_KEYWORD_IN_H1**: Primary keyword not in H1
- **MISSING_KEYWORD_IN_INTRO**: Primary keyword not in first 100 words
- **LOW_KEYWORD_DENSITY**: Below 1% keyword density
- **MISSING_FAQ_SECTION**: No FAQ or question-based section
- **THIN_CONTENT**: Word count below 2000

### Step 2: Web Research (Auto-RAG)
For each detected gap, the system:
1. Generates a targeted search query
2. Searches DuckDuckGo for relevant results
3. Scrapes the top results using BeautifulSoup
4. Extracts the most relevant passages using TF-IDF similarity scoring
5. Presents the best matching data to the user

### Step 3: Interactive Approval Loop
For each gap, the user is presented with a detailed proposal:
```
╔══════════════════════════════════════════════════════════════╗
║  GAP #3 of 12  |  Type: MISSING_STATISTIC
║  Severity: ⚠️ WARNING  |  Attempt: 1/3
╠══════════════════════════════════════════════════════════════╣
║  📍 Location: Section 'Podcast Growth', Paragraph 2
║  📋 Issue: Found vague claim 'many people' without data
║
║  📝 Current Text:
║  "Many podcasters report significant growth in their..."
║
║  🔍 Search Query: "podcast listener growth statistics 2024"
║
║  ✅ Proposed Data (Source: Edison Research):
║  "According to Edison Research, 42 million Americans..."
║
║  📎 Source: https://www.edisonresearch.com/...
╠══════════════════════════════════════════════════════════════╣
║  [A]ccept  [R]eject  [S]kip  [E]dit Query  [Q]uit  [*]All  ║
╚══════════════════════════════════════════════════════════════╝
```

**User Actions:**
- **[A]ccept**: Approve the data — it will be automatically injected into the draft
- **[R]eject**: Reject — the system re-searches with a refined query and presents new data
- **[S]kip**: Skip this gap entirely
- **[E]dit Query**: Provide your own search query for better results
- **[Q]uit**: Stop the loop and save all changes made so far
- **[*]All**: Accept all remaining proposals automatically

**Loop Behavior**: If rejected, the system retries up to 3 times with refined queries before auto-skipping.

### Step 4: Implementation
When a change is accepted, it is safely injected into the markdown:
- Statistics are inserted inline with source citations
- External links are added with proper markdown formatting
- Meta titles/descriptions are added to frontmatter
- FAQ sections are inserted before the conclusion
- All changes preserve existing markdown structure

### Step 5: Security & Logging
- A `.bak` backup is created before any modifications
- Every change is logged with timestamp, gap type, old text, new text, and source URL
- A detailed change log is saved to `drafts/auto-fill-log-[date].md`
- Web scraping includes rate limiting, content sanitization, and URL validation

## Running Directly via Python
```bash
python data_sources/modules/auto_implementer.py drafts/your-article.md "primary keyword"
```

## Integration with Other Commands
Run `/auto-fill` after `/write` or `/optimize` to automatically fill in the gaps identified by the SEO optimizer:

```
1. /write [topic]              → Creates draft
2. /optimize drafts/article.md → Identifies gaps
3. /auto-fill drafts/article.md "keyword"  → Fills gaps interactively
4. /optimize drafts/article.md → Final verification
```

## Output
- **Modified Draft**: Updated in-place with approved changes
- **Backup File**: `drafts/[article].md.bak` (original before changes)
- **Change Log**: `drafts/auto-fill-log-[date].md` with full audit trail

## Security Features
- Backup created before any file modifications
- Rate limiting (2-second delay between web requests)
- Content sanitization (HTML stripping, entity decoding)
- URL validation (blocks javascript:, data:, file: schemes)
- robots.txt compliance before scraping
- Content size cap (500KB per page)
- User-Agent identification: `SEOMachine/1.0 (Content Research Bot)`
- Full audit trail in change log

## Quality Standards
- All proposed data includes source attribution
- User maintains full control over every change
- No changes are made without explicit approval (unless "Accept All" is chosen)
- Original content structure is preserved
