from flask import Flask, render_template, request, jsonify
from scraper.scraper import scrape_articles
from scraper.summarizer import generate_summary
from scraper.database import save_article, get_all_articles
import threading

app = Flask(__name__)
scraping_status = {"running": False, "progress": [], "done": False, "error": None}


@app.route("/")
def index():
    articles = get_all_articles()
    return render_template("index.html", articles=articles)


@app.route("/scrape", methods=["POST"])
def scrape():
    data = request.json
    url = data.get("url", "").strip()
    if not url:
        return jsonify({"error": "No URL provided"}), 400

    scraping_status["running"] = True
    scraping_status["progress"] = []
    scraping_status["done"] = False
    scraping_status["error"] = None

    def run_scrape():
        try:
            scraping_status["progress"].append("🔍 Scraping articles from URL...")
            articles = scrape_articles(url)
            if not articles:
                scraping_status["error"] = "No articles found at the provided URL."
                scraping_status["done"] = True
                scraping_status["running"] = False
                return

            scraping_status["progress"].append(f"✅ Found {len(articles)} articles. Generating AI summaries...")
            for i, article in enumerate(articles):
                scraping_status["progress"].append(f"🤖 Summarizing article {i+1}/{len(articles)}: {article['title'][:50]}...")
                article["summary"] = generate_summary(article["content"])
                save_article(article)

            scraping_status["progress"].append("💾 All articles saved to Supabase!")
            scraping_status["done"] = True
            scraping_status["running"] = False
        except Exception as e:
            scraping_status["error"] = str(e)
            scraping_status["done"] = True
            scraping_status["running"] = False

    thread = threading.Thread(target=run_scrape)
    thread.start()
    return jsonify({"message": "Scraping started"})


@app.route("/status")
def status():
    return jsonify(scraping_status)


@app.route("/articles")
def articles():
    data = get_all_articles()
    return jsonify(data)


if __name__ == "__main__":
    app.run(debug=True, port=5000)