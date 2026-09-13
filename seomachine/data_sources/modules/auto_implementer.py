"""
auto_implementer.py

This module implements the AutoImplementer class, which provides an interactive
approval and auto-implementation orchestration loop. It uses SEOGapDetector to find
gaps in a Markdown draft, searches for data to fill those gaps using WebRAGScraper,
presents proposals to the user, and applies approved changes to the draft.
"""

import os
import sys
import json
import shutil
import re
from typing import Dict, List, Optional, Any
from datetime import datetime

try:
    from .web_rag_scraper import WebRAGScraper
    from .seo_gap_detector import SEOGapDetector
except ImportError:
    from web_rag_scraper import WebRAGScraper
    from seo_gap_detector import SEOGapDetector


class AutoImplementer:
    """
    Orchestrates the interactive process of finding SEO gaps, researching data,
    and automatically implementing the changes into a markdown draft.
    """

    def __init__(
        self,
        draft_path: str,
        primary_keyword: Optional[str] = None,
        secondary_keywords: Optional[List[str]] = None,
        max_retries: int = 3
    ) -> None:
        """
        Initialize the AutoImplementer.

        Args:
            draft_path: Path to the markdown draft file.
            primary_keyword: The main keyword the draft targets.
            secondary_keywords: Additional keywords to consider.
            max_retries: Maximum number of research attempts per gap.
        """
        self.draft_path = draft_path
        self.primary_keyword = primary_keyword
        self.secondary_keywords = secondary_keywords or []
        self.max_retries = max_retries

        self.scraper = WebRAGScraper()
        self.draft_content = self._read_draft()
        self.detector = SEOGapDetector(
            primary_keyword=self.primary_keyword,
            secondary_keywords=self.secondary_keywords
        )

        self.changes_applied = 0
        self.changes_rejected = 0
        self.changes_skipped = 0
        self.action_log: List[Dict[str, Any]] = []

    def _read_draft(self) -> str:
        """Read the content of the markdown draft."""
        if not os.path.exists(self.draft_path):
            raise FileNotFoundError(f"Draft not found at {self.draft_path}")
        with open(self.draft_path, "r", encoding="utf-8") as f:
            return f.read()

    def _write_draft(self, content: str) -> None:
        """Write the content to the markdown draft."""
        with open(self.draft_path, "w", encoding="utf-8") as f:
            f.write(content)

    def run(self) -> Dict[str, Any]:
        """
        Main entry point. Runs the full interactive loop.
        
        Returns:
            A summary dictionary of all changes made.
        """
        print(f"Starting auto-implementation for: {self.draft_path}")
        
        # 1. Create a backup
        backup_path = self._create_backup()
        print(f"Backup created at: {backup_path}")

        # 2. Detect Gaps
        gaps = self._detect_gaps()
        if not gaps:
            print("No gaps detected. Draft is fully optimized!")
            return self._generate_summary()

        print(f"Detected {len(gaps)} potential gaps to fill.")

        accept_all = False

        # 3. Process each gap
        for i, gap in enumerate(gaps, 1):
            if accept_all:
                print(f"\nAuto-processing gap #{i} due to 'Accept All'...")
            
            attempt = 1
            query = gap.get('search_query', f"seo {gap.get('type', '')} {self.primary_keyword or ''}")
            
            while attempt <= self.max_retries:
                # 4. Research data
                print(f"\nResearching gap #{i} (Attempt {attempt}/{self.max_retries}): {query}")
                research_data = self._research_gap(query)
                
                if accept_all:
                    decision = 'accept'
                else:
                    # 5. Present proposal
                    proposal = self._format_proposal(gap, research_data, i, len(gaps), attempt)
                    print(proposal)
                    
                    # 6. Get user decision
                    decision = self._get_user_decision()

                if decision == 'accept':
                    success = self._apply_change(gap, research_data)
                    if success:
                        self.changes_applied += 1
                        print("✅ Change applied successfully.")
                    else:
                        print("❌ Failed to apply change.")
                    break
                
                elif decision == 'accept_all':
                    accept_all = True
                    success = self._apply_change(gap, research_data)
                    if success:
                        self.changes_applied += 1
                        print("✅ Change applied successfully.")
                    else:
                        print("❌ Failed to apply change.")
                    break

                elif decision == 'skip':
                    self.changes_skipped += 1
                    print("⏭️ Skipped.")
                    break
                
                elif decision == 'reject':
                    self.changes_rejected += 1
                    attempt += 1
                    if attempt <= self.max_retries:
                        query = self._refine_query(query, attempt)
                        print("🔄 Retrying with refined query...")
                    else:
                        print("⚠️ Max retries reached. Skipping.")
                
                elif decision == 'edit':
                    new_query = input("Enter new search query: ").strip()
                    if new_query:
                        query = new_query
                    attempt += 1
                    
                elif decision == 'quit':
                    print("🛑 Quitting auto-implementation loop.")
                    summary = self._generate_summary()
                    self._save_change_log(summary)
                    return summary
            
            if attempt > self.max_retries and decision not in ('accept', 'skip', 'quit', 'accept_all'):
                self.changes_skipped += 1
                print("⚠️ Auto-skipped due to max retries.")

        # 7. Finalize
        summary = self._generate_summary()
        self._save_change_log(summary)
        print("\n🎉 Auto-implementation complete!")
        return summary

    def _detect_gaps(self) -> List[Dict[str, Any]]:
        """Use SEOGapDetector to find all gaps in the draft."""
        result = self.detector.detect_gaps(self.draft_content)
        return result.get('gaps', [])

    def _research_gap(self, query: str) -> Dict[str, Any]:
        """Use WebRAGScraper to find data for a specific gap."""
        try:
            result = self.scraper.research(query, num_results=3, passages_per_page=2)
            sources = result.get('sources', [])
            if sources:
                # Find the best passage across all sources
                best_passage = ""
                best_score = 0
                best_url = ""
                best_title = ""
                for source in sources:
                    for passage in source.get('passages', []):
                        score = passage.get('relevance_score', passage.get('score', 0))
                        if score > best_score:
                            best_score = score
                            best_passage = passage.get('text', '')
                            best_url = source.get('url', '')
                            best_title = source.get('title', '')
                if best_passage:
                    return {
                        "proposed_text": best_passage[:300],
                        "source_url": best_url,
                        "source_name": best_title
                    }
            return {
                "proposed_text": "No specific data found.",
                "source_url": "",
                "source_name": ""
            }
        except Exception as e:
            return {
                "proposed_text": f"Error during research: {str(e)}",
                "source_url": "",
                "source_name": ""
            }

    def _format_proposal(self, gap: Dict[str, Any], research: Dict[str, Any], index: int, total: int, attempt: int) -> str:
        """Format a human-readable proposal for the terminal."""
        gap_type = gap.get("gap_type", "UNKNOWN_GAP")
        severity = gap.get("severity", "suggestion")
        location = gap.get("location", "Unknown Location")
        current_text = gap.get("current_text", "")
        description = gap.get("description", "")
        
        proposed_data = research.get("proposed_text", "")
        source_url = research.get("source_url", "")
        source_name = research.get("source_name", "Unknown")

        severity_icons = {
            "critical": "🔴 CRITICAL",
            "warning": "⚠️ WARNING",
            "suggestion": "ℹ️ SUGGESTION"
        }
        severity_icon = severity_icons.get(severity, "ℹ️ INFO")
        # Truncate long text for terminal display
        display_text = (current_text[:80] + "...") if len(current_text) > 80 else current_text
        display_proposal = (proposed_data[:120] + "...") if len(proposed_data) > 120 else proposed_data
        
        lines = [
            "",
            "╔══════════════════════════════════════════════════════════════╗",
            f"║  GAP #{index} of {total}  |  Type: {gap_type}",
            f"║  Severity: {severity_icon}  |  Attempt: {attempt}/{self.max_retries}",
            "╠══════════════════════════════════════════════════════════════╣",
            f"║  📍 Location: {location}",
            f"║  📋 Issue: {description}",
            "║",
            "║  📝 Current Text:",
            f"║  \"{display_text}\"",
            "║",
            f"║  🔍 Search Query: \"{gap.get('search_query', 'N/A')}\"",
            "║",
            f"║  ✅ Proposed Data (Source: {source_name}):",
            f"║  \"{display_proposal}\"",
            "║",
            f"║  📎 Source: {source_url}",
            "╠══════════════════════════════════════════════════════════════╣",
            "║  [A]ccept  [R]eject  [S]kip  [E]dit Query  [Q]uit  [*]All  ║",
            "╚══════════════════════════════════════════════════════════════╝"
        ]
        return "\n".join(lines)

    def _get_user_decision(self) -> str:
        """Prompt user and return standardized decision."""
        valid_choices = {'a': 'accept', 'r': 'reject', 's': 'skip', 'e': 'edit', 'q': 'quit', '*': 'accept_all'}
        while True:
            choice = input("Action [A/R/S/E/Q/*]: ").strip().lower()
            if choice in valid_choices:
                return valid_choices[choice]
            print("Invalid choice. Please enter A, R, S, E, Q, or *.")

    def _apply_change(self, gap: Dict[str, Any], research: Dict[str, Any]) -> bool:
        """
        Inject the approved data into the markdown draft file based on gap type.
        """
        draft_content = self._read_draft()
        gap_type = gap.get("gap_type", "")
        original_content = draft_content
        applied = False

        if gap_type == "MISSING_STATISTIC":
            # Append stat to current_text location
            current_text = gap.get("current_text", "")
            if current_text and current_text in draft_content:
                source_url = research.get('source_url', '')
                citation = f" ([source]({source_url}))" if source_url else ""
                new_text = f"{current_text} {research.get('proposed_text', '')}{citation}"
                draft_content = draft_content.replace(current_text, new_text, 1)
                applied = True

        elif gap_type == "MISSING_EXTERNAL_LINK":
            current_text = gap.get("current_text", "")
            source_url = research.get('source_url', '')
            source_name = research.get('source_name', 'source')
            if source_url:
                # Find a good insertion point — after the first paragraph
                sections = draft_content.split('\n\n')
                if len(sections) > 2:
                    sections[2] += f"\n\nFor more information, see [{source_name}]({source_url})."
                    draft_content = '\n\n'.join(sections)
                    applied = True

        elif gap_type in ("MISSING_META_TITLE", "MISSING_META_DESCRIPTION"):
            # Simple frontmatter update
            title = research.get('proposed_text', 'SEO Optimized Title')
            if not draft_content.startswith("---"):
                draft_content = f"---\ntitle: {title}\n---\n\n" + draft_content
            else:
                # Basic frontmatter injection
                draft_content = draft_content.replace("---\n", f"---\ntitle: {title}\n", 1)
            applied = True

        elif gap_type == "MISSING_KEYWORD_IN_H1":
            # Try to replace H1
            h1_match = re.search(r"^#\s+(.+)$", draft_content, re.MULTILINE)
            if h1_match:
                old_h1 = h1_match.group(0)
                new_h1 = f"# {self.primary_keyword.title()}: {h1_match.group(1)}" if self.primary_keyword else old_h1
                draft_content = draft_content.replace(old_h1, new_h1, 1)
                applied = True
            else:
                # Add H1 at top
                draft_content = f"# {self.primary_keyword.title()}\n\n" + draft_content
                applied = True

        elif gap_type == "MISSING_FAQ_SECTION":
            faq_section = f"\n\n## Frequently Asked Questions\n\n**Q: What is {self.primary_keyword}?**\nA: {research.get('proposed_text', '')}\n\n"
            # Append before conclusion or at end
            if "## Conclusion" in draft_content:
                draft_content = draft_content.replace("## Conclusion", faq_section + "## Conclusion", 1)
            else:
                draft_content += faq_section
            applied = True

        else:
            # Generic fallback: append to end
            draft_content += f"\n\n<!-- SEO Update: {gap_type} -->\n{research.get('proposed_text', '')} - {research.get('source_url', '')}\n"
            applied = True

        if applied:
            self._write_draft(draft_content)
            self.action_log.append({
                "timestamp": datetime.now().isoformat(),
                "gap_type": gap_type,
                "action": "applied",
                "source_url": research.get("source_url", "")
            })
            return True
            
        return False

    def _refine_query(self, original_query: str, attempt: int) -> str:
        """Generate a refined/improved search query for retry."""
        return f"{original_query} data statistics {datetime.now().year}"

    def _create_backup(self) -> str:
        """Create a backup of the draft before any modifications."""
        backup_path = f"{self.draft_path}.bak"
        shutil.copy2(self.draft_path, backup_path)
        return backup_path

    def _generate_summary(self) -> Dict[str, Any]:
        """Generate final summary: gaps found, approved, rejected, skipped, changes applied."""
        return {
            "draft_path": self.draft_path,
            "total_gaps_processed": self.changes_applied + self.changes_rejected + self.changes_skipped,
            "applied_count": self.changes_applied,
            "rejected_count": self.changes_rejected,
            "skipped_count": self.changes_skipped,
            "timestamp": datetime.now().isoformat()
        }

    def _save_change_log(self, summary: Dict[str, Any]) -> str:
        """Save a detailed changelog to drafts/auto-fill-log-[date].md"""
        draft_dir = os.path.dirname(self.draft_path)
        if not draft_dir:
            draft_dir = "."
        
        date_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        log_path = os.path.join(draft_dir, f"auto-fill-log-{date_str}.md")
        
        log_content = [
            f"# Auto-Implementer Change Log",
            f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**Draft File:** `{self.draft_path}`",
            f"\n## Summary",
            f"- Changes Applied: {summary['applied_count']}",
            f"- Changes Rejected: {summary['rejected_count']}",
            f"- Changes Skipped: {summary['skipped_count']}",
            "\n## Action Details\n"
        ]
        
        for action in self.action_log:
            log_content.append(f"- [{action['timestamp']}] {action['gap_type']} | Status: {action['action']} | Source: {action['source_url']}")
            
        with open(log_path, "w", encoding="utf-8") as f:
            f.write("\n".join(log_content))
            
        return log_path


def auto_fill_draft(
    draft_path: str, 
    primary_keyword: Optional[str] = None, 
    secondary_keywords: Optional[List[str]] = None,
    max_retries: int = 3
) -> Dict[str, Any]:
    """
    Convenience function to run the AutoImplementer on a specific draft.
    """
    implementer = AutoImplementer(
        draft_path=draft_path,
        primary_keyword=primary_keyword,
        secondary_keywords=secondary_keywords,
        max_retries=max_retries
    )
    return implementer.run()


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Usage: python auto_implementer.py <draft_file> [primary_keyword]')
        sys.exit(1)
        
    path = sys.argv[1]
    keyword = sys.argv[2] if len(sys.argv) > 2 else None
    
    try:
        result = auto_fill_draft(path, keyword)
        print(f'\nDone. {result["applied_count"]} changes applied.')
    except Exception as e:
        print(f"Error running auto_implementer: {e}")
        sys.exit(1)
