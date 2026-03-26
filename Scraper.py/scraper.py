import requests
from bs4 import BeautifulSoup
from datetime import datetime
from urllib.parse import urljoin, urlparse
import re


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def clean_text(text):
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_date(soup):
    selectors = [
        {"name": "meta", "attrs": {"property": "article:published_time"}},
        {"name": "meta", "attrs": {"name": "pubdate"}},
        {"name": "meta", "attrs": {"name": "date"}},
        {"name": "time"},
    ]
    for sel in selectors:
        tag = soup.find(**sel)
        if tag:
            val = tag.get("content") or tag.get("datetime") or tag.get_text()
            if val:
                try:
                    for fmt in [
                        "%Y-%m-%dT%H:%M:%S%z",
                        "%Y-%m-%dT%H:%M:%SZ",
                        "%Y-%m-%d",
                        "%B %d, %Y",
                        "%d %B %Y",
                    ]:
                        try:
                            return datetime.strptime(val[:25], fmt).strftime("%Y-%m-%d")
                        except ValueError:
                            continue
                except Exception:
                    pass
    return datetime.now().strftime("%Y-%m-%d")


def get_article_content(url):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
            tag.decompose()

        title = ""
        title_tag = soup.find("h1") or soup.find("title")
        if title_tag:
            title = clean_text(title_tag.get_text())

        content = ""
        article_tag = soup.find("article") or soup.find("main") or soup.find(
            "div", class_=re.compile(r"article|content|post|entry|story", re.I)
        )
        if article_tag:
            paragraphs = article_tag.find_all("p")
        else:
            paragraphs = soup.find_all("p")

        content = " ".join(clean_text(p.get_text()) for p in paragraphs if len(p.get_text()) > 40)
        pub_date = extract_date(soup)

        return {"title": title, "url": url, "content": content[:5000], "published_date": pub_date}
    except Exception as e:
        return None


def scrape_articles(base_url):
    try:
        resp = requests.get(base_url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except Exception as e:
        raise Exception(f"Failed to fetch URL: {e}")

    soup = BeautifulSoup(resp.text, "html.parser")
    domain = urlparse(base_url).scheme + "://" + urlparse(base_url).netloc

    links = set()
    for a_tag in soup.find_all("a", href=True):
        href = a_tag["href"]
        full_url = urljoin(base_url, href)
        parsed = urlparse(full_url)
        if parsed.netloc == urlparse(base_url).netloc and parsed.path not in ["/", ""]:
            links.add(full_url)

    links = list(links)[:10]

    articles = []
    seen_titles = set()

    for link in links:
        article = get_article_content(link)
        if article and article["content"] and len(article["content"]) > 200:
            if article["title"] not in seen_titles:
                seen_titles.add(article["title"])
                articles.append(article)

    if not articles:
        article = get_article_content(base_url)
        if article and article["content"]:
            articles.append(article)

    return articles[:8]