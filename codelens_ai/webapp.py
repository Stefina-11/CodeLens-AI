from flask import Flask, request, jsonify, send_from_directory
from codelens_ai.core.metrics_analyzer import MetricsAnalyzer
import os

app = Flask(__name__, static_folder="static", template_folder="static")

@app.route("/", methods=["GET"])
def index():
    return send_from_directory(app.static_folder, "index.html")

@app.route("/api/analyze", methods=["POST"])
def analyze():
    payload = request.get_json(silent=True) or {}
    code = payload.get("code", "")
    if not isinstance(code, str):
        return jsonify({"error": "invalid payload, expected JSON with 'code' string"}), 400
    analyzer = MetricsAnalyzer(code)
    try:
        results = analyzer.analyze()
        return jsonify(results)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
