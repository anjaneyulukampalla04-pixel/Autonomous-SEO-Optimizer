"""
Tests for Auto-RAG SEO modules: web_rag_scraper, seo_gap_detector, auto_implementer.

Run from repo root:
    python -m pytest tests/test_auto_rag.py -v
"""

import os
import sys
import tempfile
import pytest

# Add the modules directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'data_sources', 'modules'))

from web_rag_scraper import WebRAGScraper
from seo_gap_detector import SEOGapDetector, detect_seo_gaps
from auto_implementer import AutoImplementer


# ============================================================
# WebRAGScraper Tests
# ============================================================

class TestWebRAGScraper:
    """Tests for the WebRAGScraper module."""

    def test_init_defaults(self):
        scraper = WebRAGScraper()
        assert scraper.max_results == 5
        assert scraper.timeout == 10
        assert scraper.delay == 2.0

    def test_init_custom(self):
        scraper = WebRAGScraper(max_results=3, timeout=5, delay=1.0)
        assert scraper.max_results == 3
        assert scraper.timeout == 5
        assert scraper.delay == 1.0

    def test_validate_url_valid(self):
        scraper = WebRAGScraper()
        assert scraper._validate_url("https://example.com") is True
        assert scraper._validate_url("http://example.com/page") is True

    def test_validate_url_invalid(self):
        scraper = WebRAGScraper()
        assert scraper._validate_url("javascript:alert(1)") is False
        assert scraper._validate_url("data:text/html,<h1>bad</h1>") is False
        assert scraper._validate_url("file:///etc/passwd") is False
        assert scraper._validate_url("") is False

    def test_sanitize_html(self):
        scraper = WebRAGScraper()
        dirty = '<p>Hello <script>alert("xss")</script> world</p>'
        clean = scraper._sanitize_html(dirty)
        assert "<script>" not in clean
        assert "alert" not in clean
        assert "Hello" in clean
        assert "world" in clean

    def test_extract_relevant_passages(self):
        scraper = WebRAGScraper()
        content = (
            "Podcasting has grown tremendously in recent years. "
            "According to Edison Research, 42 million Americans listen weekly. "
            "The weather today is sunny and warm in California. "
            "Podcast advertising revenue reached $2 billion in 2023. "
            "Cats are the most popular pets on the internet."
        )
        passages = scraper.extract_relevant_passages(content, "podcast growth statistics", top_n=2)
        assert len(passages) <= 2
        # The most relevant passages should be about podcasting, not weather or cats
        if passages:
            assert "podcast" in passages[0]['text'].lower() or "edison" in passages[0]['text'].lower()


# ============================================================
# SEOGapDetector Tests
# ============================================================

SAMPLE_ARTICLE = """# How to Start a Podcast

Starting a podcast is easier than you think. Many people report that podcasting changed their career.

## Choose Your Topic

Pick a topic you're passionate about. Studies show that niche topics perform better.

## Get Equipment

You'll need a microphone, headphones, and recording software. Most users agree that USB microphones are the best for beginners.

## Record Your First Episode

Start recording! Don't worry about perfection on your first try.

## Publish Your Podcast

Upload to a podcast hosting platform and distribute to directories.

Ready to start your podcast? Begin today with these simple steps.
"""

SAMPLE_ARTICLE_WITH_LINKS = """# How to Start a Podcast

Starting a podcast is easier than you think.

## Choose Your Topic

Pick a topic you're passionate about. According to [Edison Research](https://edisonresearch.com), podcasting is growing.
See also [Podcast Stats 2024](https://www.statista.com/topics/podcast/).

Check our [getting started guide](/guides/getting-started) for more details.
Also see our [equipment page](/equipment) and [hosting comparison](/hosting).
"""


class TestSEOGapDetector:
    """Tests for the SEOGapDetector module."""

    def test_detect_missing_statistics(self):
        detector = SEOGapDetector(primary_keyword="start a podcast")
        result = detector.detect_gaps(SAMPLE_ARTICLE)
        stat_gaps = [g for g in result['gaps'] if g['gap_type'] == 'MISSING_STATISTIC']
        # Should find vague claims like "Many people report", "Studies show", "Most users agree"
        assert len(stat_gaps) >= 1

    def test_detect_missing_external_links(self):
        detector = SEOGapDetector(primary_keyword="start a podcast")
        result = detector.detect_gaps(SAMPLE_ARTICLE)
        link_gaps = [g for g in result['gaps'] if g['gap_type'] == 'MISSING_EXTERNAL_LINK']
        # No external links in SAMPLE_ARTICLE
        assert len(link_gaps) >= 1

    def test_no_missing_external_links_when_present(self):
        detector = SEOGapDetector(primary_keyword="start a podcast")
        result = detector.detect_gaps(SAMPLE_ARTICLE_WITH_LINKS)
        link_gaps = [g for g in result['gaps'] if g['gap_type'] == 'MISSING_EXTERNAL_LINK']
        assert len(link_gaps) == 0

    def test_detect_keyword_in_h1(self):
        detector = SEOGapDetector(primary_keyword="start a podcast")
        result = detector.detect_gaps(SAMPLE_ARTICLE)
        h1_gaps = [g for g in result['gaps'] if g['gap_type'] == 'MISSING_KEYWORD_IN_H1']
        # "How to Start a Podcast" contains "start a podcast"
        assert len(h1_gaps) == 0

    def test_detect_missing_keyword_in_h1(self):
        detector = SEOGapDetector(primary_keyword="podcast monetization")
        result = detector.detect_gaps(SAMPLE_ARTICLE)
        h1_gaps = [g for g in result['gaps'] if g['gap_type'] == 'MISSING_KEYWORD_IN_H1']
        assert len(h1_gaps) >= 1

    def test_detect_thin_content(self):
        short_content = "# Short Article\n\nThis is very short content."
        detector = SEOGapDetector(primary_keyword="test")
        result = detector.detect_gaps(short_content)
        thin_gaps = [g for g in result['gaps'] if g['gap_type'] == 'THIN_CONTENT']
        assert len(thin_gaps) >= 1

    def test_detect_missing_meta(self):
        detector = SEOGapDetector(primary_keyword="test")
        result = detector.detect_gaps(SAMPLE_ARTICLE, meta_title=None, meta_description=None)
        meta_gaps = [g for g in result['gaps'] if 'META' in g['gap_type']]
        assert len(meta_gaps) >= 2  # Both title and description missing

    def test_gap_structure(self):
        detector = SEOGapDetector(primary_keyword="start a podcast")
        result = detector.detect_gaps(SAMPLE_ARTICLE)
        assert 'total_gaps' in result
        assert 'gaps' in result
        assert 'summary' in result
        if result['gaps']:
            gap = result['gaps'][0]
            assert 'gap_type' in gap
            assert 'severity' in gap
            assert 'location' in gap
            assert 'description' in gap

    def test_convenience_function(self):
        result = detect_seo_gaps(SAMPLE_ARTICLE, primary_keyword="start a podcast")
        assert 'total_gaps' in result
        assert 'gaps' in result


# ============================================================
# AutoImplementer Tests
# ============================================================

class TestAutoImplementer:
    """Tests for the AutoImplementer module."""

    def test_init_with_valid_file(self, tmp_path):
        draft = tmp_path / "test-draft.md"
        draft.write_text(SAMPLE_ARTICLE, encoding="utf-8")
        impl = AutoImplementer(str(draft), primary_keyword="start a podcast")
        assert impl.draft_path == str(draft)
        assert impl.primary_keyword == "start a podcast"

    def test_init_with_missing_file(self):
        with pytest.raises(FileNotFoundError):
            AutoImplementer("/nonexistent/file.md", primary_keyword="test")

    def test_create_backup(self, tmp_path):
        draft = tmp_path / "test-draft.md"
        draft.write_text(SAMPLE_ARTICLE, encoding="utf-8")
        impl = AutoImplementer(str(draft), primary_keyword="test")
        backup_path = impl._create_backup()
        assert os.path.exists(backup_path)
        assert backup_path.endswith(".bak")
        with open(backup_path, "r", encoding="utf-8") as f:
            assert f.read() == SAMPLE_ARTICLE

    def test_detect_gaps(self, tmp_path):
        draft = tmp_path / "test-draft.md"
        draft.write_text(SAMPLE_ARTICLE, encoding="utf-8")
        impl = AutoImplementer(str(draft), primary_keyword="start a podcast")
        gaps = impl._detect_gaps()
        assert isinstance(gaps, list)
        assert len(gaps) > 0

    def test_generate_summary(self, tmp_path):
        draft = tmp_path / "test-draft.md"
        draft.write_text(SAMPLE_ARTICLE, encoding="utf-8")
        impl = AutoImplementer(str(draft), primary_keyword="test")
        summary = impl._generate_summary()
        assert 'applied_count' in summary
        assert 'rejected_count' in summary
        assert 'skipped_count' in summary
        assert summary['applied_count'] == 0

    def test_refine_query(self, tmp_path):
        draft = tmp_path / "test-draft.md"
        draft.write_text(SAMPLE_ARTICLE, encoding="utf-8")
        impl = AutoImplementer(str(draft), primary_keyword="test")
        refined = impl._refine_query("podcast growth", 2)
        assert "podcast growth" in refined
        assert "data" in refined or "statistics" in refined


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
