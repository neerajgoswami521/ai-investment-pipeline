import urllib.parse
import time
import requests
from bs4 import BeautifulSoup
import html2text
from duckduckgo_search import DDGS

def fetch_url(url: str, timeout: int = 10) -> str:
    """Fetches text content of a URL using requests with headers to look like a browser."""
    if not url or not (url.startswith("http://") or url.startswith("https://")):
        return f"Error: Invalid URL '{url}'"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Referer': 'https://www.google.com/'
    }
    try:
        response = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        if response.status_code == 200:
            return response.text
        else:
            return f"Error: Web server returned HTTP status code {response.status_code}"
    except requests.exceptions.Timeout:
        return "Error: Connection timed out"
    except Exception as e:
        return f"Error: Could not retrieve webpage ({str(e)})"

def clean_html_to_markdown(html_content: str) -> str:
    """Extracts main body text from HTML and converts it to clean markdown."""
    if not html_content or html_content.startswith("Error:"):
        return html_content
        
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Strip script, style, nav, and other header/footer noise
        for element in soup(["script", "style", "nav", "footer", "header", "iframe", "noscript"]):
            element.decompose()
            
        # Convert HTML structure to Markdown
        h = html2text.HTML2Text()
        h.ignore_images = True
        h.ignore_links = False
        h.bypass_tables = False
        h.ignore_emphasis = False
        
        markdown_text = h.handle(str(soup))
        
        # Clean up lines and whitespace
        lines = [line.strip() for line in markdown_text.split('\n')]
        clean_lines = [l for l in lines if l]
        
        # Return first 12,000 characters to keep prompt sizing reasonable
        return '\n'.join(clean_lines)[:12000]
    except Exception as e:
        return f"Error cleaning HTML: {str(e)}"

def search_ddg(query: str, max_results: int = 10) -> list:
    """Searches DuckDuckGo and returns a list of results (title, link, snippet)."""
    results = []
    print(f"[*] Searching DuckDuckGo for: '{query}'")
    try:
        with DDGS() as ddgs:
            # text query
            ddg_results = list(ddgs.text(query, max_results=max_results))
            for r in ddg_results:
                results.append({
                    "title": r.get("title", ""),
                    "link": r.get("href", ""),
                    "snippet": r.get("body", "")
                })
    except Exception as e:
        print(f"[!] DuckDuckGo search failed: {e}")
    return results

def search_hn(query: str, max_results: int = 15) -> list:
    """Searches Hacker News via public Algolia API for matching stories."""
    results = []
    print(f"[*] Searching Hacker News for: '{query}'")
    try:
        # We search both story title and text
        encoded_query = urllib.parse.quote(query)
        url = f"https://hn.algolia.com/api/v1/search?query={encoded_query}&tags=story"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            hits = response.json().get("hits", [])[:max_results]
            for hit in hits:
                story_url = hit.get("url")
                hn_comments_url = f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
                
                results.append({
                    "title": hit.get("title", ""),
                    "link": story_url if story_url else hn_comments_url,
                    "hn_link": hn_comments_url,
                    "snippet": f"HN Launch/Discussion: {hit.get('points', 0)} points, {hit.get('num_comments', 0)} comments. Author: {hit.get('author')}",
                    "points": hit.get("points", 0),
                    "comments_count": hit.get("num_comments", 0),
                    "hn_id": hit.get("objectID")
                })
        else:
            print(f"[!] HN search returned code {response.status_code}")
    except Exception as e:
        print(f"[!] Hacker News search failed: {e}")
    return results

def scrape_homepage_and_extract_info(url: str) -> dict:
    """Scrapes a startup's homepage and extracts raw clean markdown content."""
    print(f"[*] Scraping homepage: {url}")
    raw_html = fetch_url(url)
    markdown_content = clean_html_to_markdown(raw_html)
    
    return {
        "url": url,
        "is_error": markdown_content.startswith("Error:"),
        "raw_text": markdown_content
    }
