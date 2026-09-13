"""
SEO Gap Detector Module

This module analyzes a Markdown draft article and detects ALL missing SEO elements.
It builds a structured list of 'gaps' that need to be filled.
"""

import re
from typing import Dict, List, Optional, Any
from collections import defaultdict


class SEOGapDetector:
    """
    Analyzes markdown content and meta information to detect SEO gaps.
    """

    def __init__(self, primary_keyword: Optional[str] = None, secondary_keywords: Optional[List[str]] = None):
        """
        Initialize the SEOGapDetector.

        Args:
            primary_keyword: The main keyword the article is targeting.
            secondary_keywords: List of secondary keywords.
        """
        self.primary_keyword = primary_keyword.lower() if primary_keyword else None
        self.secondary_keywords = [k.lower() for k in secondary_keywords] if secondary_keywords else []

    def detect_gaps(self, content: str, meta_title: Optional[str] = None, meta_description: Optional[str] = None) -> Dict[str, Any]:
        """
        Detect gaps in the provided content and meta information.

        Args:
            content: The markdown content of the article.
            meta_title: The meta title of the article.
            meta_description: The meta description of the article.

        Returns:
            A dictionary containing total gaps, severity counts, the list of gaps, and a summary.
        """
        gaps = []
        
        # Run detection methods
        gaps.extend(self._detect_meta_issues(meta_title, meta_description))
        gaps.extend(self._detect_missing_statistics(content))
        gaps.extend(self._detect_missing_external_links(content))
        gaps.extend(self._detect_missing_internal_links(content))
        gaps.extend(self._detect_keyword_issues(content))
        gaps.extend(self._detect_content_gaps(content))
        
        # Summarize results
        counts = defaultdict(int)
        for gap in gaps:
            counts[gap['severity']] += 1
            
        total_gaps = len(gaps)
        
        return {
            'total_gaps': total_gaps,
            'critical_count': counts.get('critical', 0),
            'warning_count': counts.get('warning', 0),
            'suggestion_count': counts.get('suggestion', 0),
            'gaps': gaps,
            'summary': f"Found {total_gaps} SEO gaps: {counts.get('critical', 0)} critical, {counts.get('warning', 0)} warnings, {counts.get('suggestion', 0)} suggestions."
        }

    def _extract_sections(self, content: str) -> List[Dict[str, Any]]:
        """
        Parse markdown into sections by heading for location tracking.
        """
        sections = []
        current_section = "Introduction"
        paragraphs = []
        
        lines = content.split('\n')
        for line in lines:
            if line.startswith('#'):
                if paragraphs:
                    sections.append({'heading': current_section, 'text': '\n'.join(paragraphs)})
                    paragraphs = []
                current_section = line.strip('# ').strip()
            else:
                if line.strip():
                    paragraphs.append(line.strip())
                    
        if paragraphs:
            sections.append({'heading': current_section, 'text': '\n'.join(paragraphs)})
            
        return sections

    def _detect_missing_statistics(self, content: str) -> List[Dict[str, Any]]:
        """
        Look for vague claim patterns without actual numbers nearby.
        """
        gaps = []
        sections = self._extract_sections(content)
        
        vague_patterns = [
            r'many people', r'studies show', r'research indicates', 
            r'most users', r'a significant number', r'it is widely known',
            r'experts agree'
        ]
        
        number_pattern = re.compile(r'\d+|one|two|three|four|five|six|seven|eight|nine|ten|percent|%')
        
        for section in sections:
            paragraphs = section['text'].split('\n')
            for i, paragraph in enumerate(paragraphs):
                for pattern in vague_patterns:
                    if re.search(pattern, paragraph, re.IGNORECASE):
                        if not number_pattern.search(paragraph):
                            gaps.append({
                                'gap_type': 'MISSING_STATISTIC',
                                'severity': 'warning',
                                'location': f"Section: {section['heading']}, Paragraph {i + 1}",
                                'current_text': paragraph,
                                'description': f"Found vague claim '{pattern}' without accompanying data or numbers.",
                                'search_query': f"statistics for {self.primary_keyword or 'topic'} {pattern.replace(' ', '+')}",
                                'implementation_hint': "Replace vague language with specific data, percentages, or numbers."
                            })
                            break # Only one missing stat per paragraph
        return gaps

    def _detect_missing_external_links(self, content: str) -> List[Dict[str, Any]]:
        """
        Count external links, flag if < 2.
        """
        gaps = []
        # Pattern for markdown links with http/https
        external_links = re.findall(r'\[.*?\]\(https?://.*?\)', content)
        
        if len(external_links) < 2:
            gaps.append({
                'gap_type': 'MISSING_EXTERNAL_LINK',
                'severity': 'critical',
                'location': 'Entire Document',
                'current_text': f"Found {len(external_links)} external links.",
                'description': "Document has fewer than 2 external authoritative links.",
                'search_query': f"authoritative sources for {self.primary_keyword or 'topic'}",
                'implementation_hint': "Add links to high-authority external sources to back up claims."
            })
            
        return gaps

    def _detect_meta_issues(self, meta_title: Optional[str], meta_description: Optional[str]) -> List[Dict[str, Any]]:
        """
        Check length, keyword presence in meta tags.
        """
        gaps = []
        
        # Meta Title
        if not meta_title:
            gaps.append({
                'gap_type': 'MISSING_META_TITLE',
                'severity': 'critical',
                'location': 'Frontmatter',
                'current_text': '',
                'description': "No meta title found.",
                'search_query': "",
                'implementation_hint': "Add a meta title between 50-60 characters."
            })
        else:
            if len(meta_title) < 40 or len(meta_title) > 60:
                gaps.append({
                    'gap_type': 'WEAK_META_TITLE',
                    'severity': 'warning',
                    'location': 'Frontmatter',
                    'current_text': meta_title,
                    'description': f"Meta title is {len(meta_title)} characters long (ideal is 50-60).",
                    'search_query': "",
                    'implementation_hint': "Adjust meta title length."
                })
            if self.primary_keyword and self.primary_keyword not in meta_title.lower():
                gaps.append({
                    'gap_type': 'WEAK_META_TITLE',
                    'severity': 'critical',
                    'location': 'Frontmatter',
                    'current_text': meta_title,
                    'description': "Primary keyword missing from meta title.",
                    'search_query': "",
                    'implementation_hint': f"Include primary keyword '{self.primary_keyword}' in meta title."
                })

        # Meta Description
        if not meta_description:
            gaps.append({
                'gap_type': 'MISSING_META_DESCRIPTION',
                'severity': 'critical',
                'location': 'Frontmatter',
                'current_text': '',
                'description': "No meta description found.",
                'search_query': "",
                'implementation_hint': "Add a meta description between 120-160 characters."
            })
        else:
            if len(meta_description) < 120 or len(meta_description) > 160:
                gaps.append({
                    'gap_type': 'WEAK_META_DESCRIPTION',
                    'severity': 'warning',
                    'location': 'Frontmatter',
                    'current_text': meta_description,
                    'description': f"Meta description is {len(meta_description)} chars (ideal 120-160).",
                    'search_query': "",
                    'implementation_hint': "Adjust meta description length."
                })
            if self.primary_keyword and self.primary_keyword not in meta_description.lower():
                gaps.append({
                    'gap_type': 'WEAK_META_DESCRIPTION',
                    'severity': 'critical',
                    'location': 'Frontmatter',
                    'current_text': meta_description,
                    'description': "Primary keyword missing from meta description.",
                    'search_query': "",
                    'implementation_hint': f"Include primary keyword '{self.primary_keyword}' in description."
                })
                
        return gaps

    def _detect_missing_internal_links(self, content: str) -> List[Dict[str, Any]]:
        """
        Count internal links, flag if < 3.
        """
        gaps = []
        # Pattern for markdown links without http/https (assuming relative/internal)
        internal_links = re.findall(r'\[.*?\]\((?!https?://).*?\)', content)
        
        if len(internal_links) < 3:
            gaps.append({
                'gap_type': 'MISSING_INTERNAL_LINK',
                'severity': 'warning',
                'location': 'Entire Document',
                'current_text': f"Found {len(internal_links)} internal links.",
                'description': "Fewer than 3 internal links detected.",
                'search_query': f"site:yourdomain.com {self.primary_keyword or 'topic'}",
                'implementation_hint': "Add more internal links to relevant content on your domain."
            })
            
        return gaps

    def _detect_keyword_issues(self, content: str) -> List[Dict[str, Any]]:
        """
        H1, intro, density checks.
        """
        gaps = []
        if not self.primary_keyword:
            return gaps
            
        content_lower = content.lower()
        
        # Missing keyword in H1
        h1_match = re.search(r'^#\s+(.*)$', content, re.MULTILINE)
        if h1_match:
            h1_text = h1_match.group(1).lower()
            if self.primary_keyword not in h1_text:
                gaps.append({
                    'gap_type': 'MISSING_KEYWORD_IN_H1',
                    'severity': 'critical',
                    'location': 'H1 Tag',
                    'current_text': h1_match.group(1),
                    'description': "Primary keyword not found in H1.",
                    'search_query': "",
                    'implementation_hint': f"Incorporate '{self.primary_keyword}' naturally into the H1."
                })
                
        # Missing keyword in intro (first 100 words roughly)
        words = re.findall(r'\b\w+\b', content)
        intro_words = ' '.join(words[:100]).lower()
        if self.primary_keyword not in intro_words:
            gaps.append({
                'gap_type': 'MISSING_KEYWORD_IN_INTRO',
                'severity': 'warning',
                'location': 'Introduction (first 100 words)',
                'current_text': ' '.join(words[:20]) + '...',
                'description': "Primary keyword not found in the first 100 words.",
                'search_query': "",
                'implementation_hint': "Add the primary keyword early in the introduction."
            })
            
        # Keyword density
        word_count = len(words)
        if word_count > 0:
            keyword_count = content_lower.count(self.primary_keyword)
            # Assuming keyword is 1 word for simple density calculation. 
            # Better approach: count occurrences * words in keyword
            keyword_words_len = len(self.primary_keyword.split())
            density = (keyword_count * keyword_words_len) / word_count
            
            if density < 0.01:
                gaps.append({
                    'gap_type': 'LOW_KEYWORD_DENSITY',
                    'severity': 'suggestion',
                    'location': 'Entire Document',
                    'current_text': f"Density: {density:.2%}",
                    'description': "Keyword density is below 1%.",
                    'search_query': "",
                    'implementation_hint': "Sprinkle the primary keyword naturally throughout the text."
                })
                
        return gaps

    def _detect_content_gaps(self, content: str) -> List[Dict[str, Any]]:
        """
        FAQ section, thin content, alt text.
        """
        gaps = []
        
        # Missing FAQ
        if not re.search(r'#+\s+.*FAQ|Frequently Asked Questions', content, re.IGNORECASE):
            gaps.append({
                'gap_type': 'MISSING_FAQ_SECTION',
                'severity': 'suggestion',
                'location': 'End of Document',
                'current_text': 'No FAQ section found.',
                'description': "No FAQ or question-based section detected.",
                'search_query': f"People also ask for {self.primary_keyword or 'topic'}",
                'implementation_hint': "Add an FAQ section at the end of the article."
            })
            
        # Thin content
        words = re.findall(r'\b\w+\b', content)
        if len(words) < 2000:
            gaps.append({
                'gap_type': 'THIN_CONTENT',
                'severity': 'warning',
                'location': 'Entire Document',
                'current_text': f"Word count: {len(words)}",
                'description': "Word count is below 2000 words.",
                'search_query': f"subtopics for {self.primary_keyword or 'topic'}",
                'implementation_hint': "Expand on subtopics to increase word count and depth."
            })
            
        # Missing Alt Text
        images = re.findall(r'!\[(.*?)\]\((.*?)\)', content)
        for alt, url in images:
            if not alt.strip():
                gaps.append({
                    'gap_type': 'MISSING_ALT_TEXT',
                    'severity': 'warning',
                    'location': f"Image: {url}",
                    'current_text': f"![]({url})",
                    'description': "Image without alt text detected.",
                    'search_query': "",
                    'implementation_hint': "Add descriptive alt text to the image."
                })
                
        return gaps


def detect_seo_gaps(content: str, primary_keyword: Optional[str] = None, secondary_keywords: Optional[List[str]] = None, meta_title: Optional[str] = None, meta_description: Optional[str] = None) -> Dict[str, Any]:
    """
    Convenience function to detect SEO gaps in markdown content.
    
    Args:
        content: The markdown content.
        primary_keyword: The main target keyword.
        secondary_keywords: List of secondary keywords.
        meta_title: The current meta title.
        meta_description: The current meta description.
        
    Returns:
        Dict containing gaps and summary.
    """
    detector = SEOGapDetector(primary_keyword, secondary_keywords)
    return detector.detect_gaps(content, meta_title, meta_description)


if __name__ == "__main__":
    # Example usage
    sample_content = """# My Awesome Guide
    
    Many people think this is a great topic. Studies show it helps.
    
    ## Section 1
    Here is some text.
    
    ![](image.png)
    
    [Click here](/internal-link)
    """
    
    gaps = detect_seo_gaps(
        content=sample_content,
        primary_keyword="awesome guide",
        meta_title="Awesome Guide",
        meta_description="A guide"
    )
    
    import json
    print(json.dumps(gaps, indent=2))
