from flask import Flask, request, jsonify, redirect, abort
from threading import Lock
import secrets, time
import validators
from datetime import datetime

app = Flask(__name__)

store = {}  # short_code → {"url": str, "created": ts, "clicks": int}
store_lock = Lock()

BASE = "http://localhost:5000"

def make_code():
    return secrets.token_urlsafe(6)

@app.route('/api/shorten', methods=['POST'])
def shorten():
    data = request.get_json()
    if not data or 'url' not in data:
        return jsonify({"detail": "Missing 'url'"}), 400
    url = data['url']
    if not validators.url(url):
        return jsonify({"detail": "Invalid URL"}), 400
    # generate unique code
    for _ in range(5):
        code = make_code()[:6]
        with store_lock:
            if code not in store:
                store[code] = {"url": url, "created": datetime.utcnow().isoformat(), "clicks": 0}
                short = BASE + '/' + code
                return jsonify({"short_code": code, "short_url": short}), 201
    return jsonify({"detail": "Failed to generate code"}), 500

@app.route('/<code>')
def redirect_to(code):
    with store_lock:
        rec = store.get(code)
        if not rec:
            abort(404)
        rec['clicks'] += 1
        url = rec['url']
    return redirect(url)

@app.route('/api/stats/<code>')
def stats(code):
    with store_lock:
        rec = store.get(code)
        if not rec:
            abort(404)
    return jsonify({
        "url": rec["url"],
        "short_code": code,
        "created_at": rec["created"],
        "clicks": rec["clicks"]
    })

@app.route("/", methods=['GET'])
def health():
    return jsonify({"status": "ok"})
