"""
Web RAG Scraper Module

This module provides a web scraper that utilizes DuckDuckGo HTML search to perform
Auto-RAG (Retrieval-Augmented Generation) style research for the SEO Machine project.
It handles searching, scraping, and extracting relevant passages using TF-IDF.
"""

import re
import time
import urllib.parse
import urllib.robotparser
from typing import List, Dict, Optional, Any
from datetime import datetime

import requests
from bs4 import BeautifulSoup
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

class WebRAGScraper:
    """
    A scraper designed to search the web and extract relevant passages for a given query.
    """

    USER_AGENT = "SEOMachine/1.0 (Content Research Bot)"
    MAX_CONTENT_LENGTH = 500 * 1024  # 500KB cap per page

    def __init__(self, max_results: int = 5, timeout: int = 10, delay: float = 2.0):
        """
        Initialize the WebRAGScraper.

        Args:
            max_results (int): Default maximum number of results to fetch.
            timeout (int): Timeout in seconds for web requests.
            delay (float): Minimum delay in seconds between requests.
        """
        self.max_results = max_results
        self.timeout = timeout
        self.delay = delay
        self.last_request_time = 0.0
        self.robot_parsers: Dict[str, urllib.robotparser.RobotFileParser] = {}
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.USER_AGENT})

    def _rate_limit(self) -> None:
        """Enforces a rate limit by sleeping if the minimum delay hasn't passed."""
        now = time.time()
        elapsed = now - self.last_request_time
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self.last_request_time = time.time()

    def _validate_url(self, url: str) -> bool:
        """
        Validates the URL to ensure it has an allowed scheme.

        Args:
            url (str): The URL to validate.

        Returns:
            bool: True if the URL is valid, False otherwise.
        """
        try:
            parsed = urllib.parse.urlparse(url)
            if parsed.scheme.lower() not in ('http', 'https'):
                return False
            if not parsed.netloc:
                return False
            return True
        except ValueError:
            return False

    def _check_robots_txt(self, url: str) -> bool:
        """
        Checks if the bot is allowed to fetch the URL according to robots.txt.

        Args:
            url (str): The URL to check.

        Returns:
            bool: True if allowed, False otherwise.
        """
        parsed = urllib.parse.urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        robots_url = f"{base_url}/robots.txt"

        if base_url not in self.robot_parsers:
            rp = urllib.robotparser.RobotFileParser()
            rp.set_url(robots_url)
            try:
                self._rate_limit()
                response = self.session.get(robots_url, timeout=self.timeout)
                if response.status_code == 200:
                    rp.parse(response.text.splitlines())
                self.robot_parsers[base_url] = rp
            except Exception:
                # If we fail to fetch or parse robots.txt, we proceed with caution
                # but assume it's allowed for the sake of resilience.
                self.robot_parsers[base_url] = rp

        return self.robot_parsers[base_url].can_fetch(self.USER_AGENT, url)

    def _sanitize_html(self, html: str) -> str:
        """
        Sanitizes raw HTML by parsing it and stripping all tags and decoding entities.

        Args:
            html (str): Raw HTML content.

        Returns:
            str: Sanitized plain text.
        """
        soup = BeautifulSoup(html, "html.parser")
        return soup.get_text(separator=" ", strip=True)

    def search(self, query: str, num_results: int = 5) -> List[Dict[str, str]]:
        """
        Searches DuckDuckGo HTML for the query.

        Args:
            query (str): The search query.
            num_results (int): The number of results to retrieve.

        Returns:
            List[Dict[str, str]]: A list of dictionaries containing title, url, and snippet.
        """
        url = "https://html.duckduckgo.com/html/"
        data = {"q": query}
        
        self._rate_limit()
        try:
            response = self.session.post(url, data=data, timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as e:
            print(f"Error searching DuckDuckGo: {e}")
            return []

        soup = BeautifulSoup(response.text, "html.parser")
        results = []
        
        for result in soup.find_all("div", class_="result"):
            if len(results) >= num_results:
                break
                
            title_tag = result.find("a", class_="result__url")
            snippet_tag = result.find("a", class_="result__snippet")
            
            if title_tag and snippet_tag:
                link = title_tag.get("href")
                title = title_tag.get_text(strip=True)
                snippet = snippet_tag.get_text(strip=True)
                
                # DuckDuckGo sometimes redirects via their own endpoint
                if link and link.startswith("//duckduckgo.com/l/?"):
                    parsed_link = urllib.parse.urlparse(link)
                    query_params = urllib.parse.parse_qs(parsed_link.query)
                    if "uddg" in query_params:
                        link = urllib.parse.unquote(query_params["uddg"][0])
                
                if link and self._validate_url(link):
                    results.append({
                        "title": title,
                        "url": link,
                        "snippet": snippet
                    })
                    
        return results

    def scrape_page(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Scrapes full page content from a URL.

        Args:
            url (str): The URL to scrape.

        Returns:
            Optional[Dict[str, Any]]: A dictionary with url, title, content, and word_count, or None if failed.
        """
        if not self._validate_url(url):
            print(f"Invalid URL: {url}")
            return None
            
        if not self._check_robots_txt(url):
            print(f"Blocked by robots.txt: {url}")
            return None

        self._rate_limit()
        try:
            # Stream the response to enforce max content length cap
            response = self.session.get(url, timeout=self.timeout, stream=True)
            response.raise_for_status()
            
            content = b""
            for chunk in response.iter_content(chunk_size=8192):
                content += chunk
                if len(content) > self.MAX_CONTENT_LENGTH:
                    print(f"Content length exceeded cap for URL: {url}")
                    break
                    
            text_content = content.decode(response.encoding or 'utf-8', errors='ignore')
            
        except requests.RequestException as e:
            print(f"Error scraping {url}: {e}")
            return None

        soup = BeautifulSoup(text_content, "html.parser")
        
        # Remove unwanted tags
        for tag in soup(["nav", "footer", "aside", "script", "style", "header", "noscript"]):
            tag.decompose()
            
        title = soup.title.string.strip() if soup.title and soup.title.string else ""
        
        # Extract main text
        main_text = self._sanitize_html(str(soup))
        words = main_text.split()
        
        return {
            "url": url,
            "title": title,
            "content": main_text,
            "word_count": len(words)
        }

    def extract_relevant_passages(self, content: str, query: str, top_n: int = 5, source_url: str = "") -> List[Dict[str, Any]]:
        """
        Extracts relevant passages from the content using TF-IDF.

        Args:
            content (str): The full content of the page.
            query (str): The search query to match against.
            top_n (int): Number of passages to return.
            source_url (str): The source URL of the content.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries containing text, relevance_score, and source_url.
        """
        # Simple paragraph splitting (can be improved with NLTK/SpaCy if needed)
        paragraphs = [p.strip() for p in re.split(r'\n+|<\/?p>', content) if len(p.strip()) > 50]
        
        if not paragraphs:
            return []
            
        vectorizer = TfidfVectorizer(stop_words='english')
        
        try:
            tfidf_matrix = vectorizer.fit_transform(paragraphs + [query])
        except ValueError:
            return []
            
        query_vec = tfidf_matrix[-1]
        doc_vecs = tfidf_matrix[:-1]
        
        similarities = cosine_similarity(query_vec, doc_vecs).flatten()
        
        # Get top indices
        top_indices = similarities.argsort()[-top_n:][::-1]
        
        results = []
        for idx in top_indices:
            score = float(similarities[idx])
            if score > 0.0:  # Only include passages with some relevance
                results.append({
                    "text": paragraphs[idx],
                    "relevance_score": score,
                    "source_url": source_url
                })
                
        return results

    def research(self, query: str, num_results: int = 5, passages_per_page: int = 3) -> Dict[str, Any]:
        """
        Performs the full pipeline: search, scrape, and extract passages.

        Args:
            query (str): The search query.
            num_results (int): Number of search results to process.
            passages_per_page (int): Number of passages to extract per page.

        Returns:
            Dict[str, Any]: The research results including query, sources, total_passages, and timestamp.
        """
        search_results = self.search(query, num_results=num_results)
        
        sources = []
        total_passages = 0
        
        for result in search_results:
            page_data = self.scrape_page(result["url"])
            if page_data and page_data["content"]:
                passages = self.extract_relevant_passages(
                    content=page_data["content"],
                    query=query,
                    top_n=passages_per_page,
                    source_url=result["url"]
                )
                
                if passages:
                    sources.append({
                        "url": result["url"],
                        "title": page_data["title"],
                        "passages": passages
                    })
                    total_passages += len(passages)
                    
        return {
            "query": query,
            "sources": sources,
            "total_passages": total_passages,
            "timestamp": datetime.now().isoformat()
        }


def web_research(query: str, num_results: int = 5) -> Dict[str, Any]:
    """
    Convenience function to perform web research.

    Args:
        query (str): The search query.
        num_results (int): The number of search results to process.

    Returns:
        Dict[str, Any]: The research results.
    """
    scraper = WebRAGScraper()
    return scraper.research(query, num_results=num_results)


if __name__ == "__main__":
    import json
    
    print("Starting Web RAG Scraper Test...")
    test_query = "podcast growth statistics 2024"
    print(f"Query: '{test_query}'")
    
    result = web_research(test_query, num_results=2)
    
    print("\nResults:")
    print(json.dumps(result, indent=2))
