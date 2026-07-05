import os
from flask import Flask, request, jsonify, Response
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app)

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
APP_SECRET = os.environ.get("APP_SECRET")  # optional shared secret to limit who can call this backend
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"


@app.route("/", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/api/messages", methods=["POST"])
def messages():
    # Optional lightweight protection: if APP_SECRET is set, require it as a header
    if APP_SECRET:
        provided = request.headers.get("X-App-Secret", "")
        if provided != APP_SECRET:
            return jsonify({"error": "unauthorized"}), 401

    if not ANTHROPIC_API_KEY:
        return jsonify({"error": "server misconfigured: ANTHROPIC_API_KEY env var not set"}), 500

    body = request.get_json(force=True, silent=True) or {}
    system = body.get("system", "")
    user_messages = body.get("messages", [])
    max_tokens = body.get("max_tokens", 2000)
    model = body.get("model", "claude-sonnet-5")

    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "system": system,
        "messages": user_messages,
    }

    try:
        resp = requests.post(
            ANTHROPIC_URL,
            headers={
                "content-type": "application/json",
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
            },
            json=payload,
            timeout=90,
        )
    except requests.RequestException as e:
        return jsonify({"error": f"upstream request failed: {e}"}), 502

    return Response(resp.content, status=resp.status_code, content_type="application/json")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
