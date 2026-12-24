import os
import random
import sqlite3
import string
from urllib.parse import urlparse

from flask import Flask, abort, redirect, request
from markupsafe import escape

app = Flask(__name__)
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "links.db")

def setup_database():
    conn = sqlite3.connect("links.db")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS links "
        "(code TEXT PRIMARY KEY, url TEXT, clicks INTEGER DEFAULT 0)"
    )
    conn.commit()
    conn.close()


setup_database()


@app.route("/", methods=["GET", "POST"])
def home():
    message = ""

    if request.method == "POST":
        url = request.form["url"]
        parts = urlparse(url)
        if parts.scheme not in ("http", "https") or parts.netloc == "":
            message = '<p class="error">Enter a full link, like https://google.com</p>'
        else:
            letters = string.ascii_letters + string.digits
            code = "".join(random.choices(letters, k=6))

            conn = sqlite3.connect(DB)
            conn.execute("INSERT INTO links (code, url) VALUES (?, ?)", (code, url))
            conn.commit()
            conn.close()

            message = f'<p class="success">Your short link: <a href="/{code}">/{code}</a></p>'

    conn = sqlite3.connect(DB)
    links = conn.execute("SELECT code, url, clicks FROM links ORDER BY rowid DESC").fetchall()
    conn.close()

    rows = ""
    for code, url, clicks in links:
        rows += f'<tr><td><a href="/{code}">/{code}</a></td><td>{escape(url)}</td><td>{clicks}</td></tr>'

    return f"""
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <link rel="stylesheet" href="/static/style.css">
    <h1>URL Shortener</h1>
    <form method="post">
        <input name="url" placeholder="Paste a link">
        <button>Shorten</button>
    </form>
    {message}
    <table>
        <tr><th>Short link</th><th>Original</th><th>Clicks</th></tr>
        {rows}
    </table>
        <form method="post" action="/clear">
        <button>Clear history</button>
    </form>
    """
@app.route("/<code>")
def follow(code):
    conn = sqlite3.connect("links.db")
    row = conn.execute("SELECT url FROM links WHERE code = ?", (code,)).fetchone()

    if row is None:
        conn.close()
        abort(404)

    conn.execute("UPDATE links SET clicks = clicks + 1 WHERE code = ?", (code,))
    conn.commit()
    conn.close()
    return redirect(row[0])

@app.route("/clear", methods=["POST"])
def clear():
    conn = sqlite3.connect(DB)
    conn.execute("DELETE FROM links")
    conn.commit()
    conn.close()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)