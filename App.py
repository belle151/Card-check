from flask import Flask, request, jsonify, send_from_directory
import requests
import statistics
import os

app = Flask(__name__, static_folder=".")

SOGLIA = 0.60
STATI_OTTIMI = ["6", "1", "2"]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)",
    "Accept-Language": "it-IT,it;q=0.9",
}

def prezzi_vinted(query):
    s = requests.Session()
    s.headers.update(HEADERS)
    s.get("https://www.vinted.it", timeout=10)
    r = s.get(
        "https://www.vinted.it/api/v2/catalog/items",
        params={
            "search_text": query,
            "status_ids[]": STATI_OTTIMI,
            "per_page": 48,
            "order": "relevance",
        },
        timeout=10,
    )
    r.raise_for_status()
    items = r.json().get("items", [])
    prezzi = []
    for it in items:
        p = it.get("price")
        if isinstance(p, dict):
            p = p.get("amount")
        try:
            prezzi.append(float(p))
        except (TypeError, ValueError):
            pass
    return prezzi

@app.route("/")
def home():
    return send_from_directory(".", "index.html")

@app.route("/manifest.json")
def manifest():
    return send_from_directory(".", "manifest.json")

@app.route("/api/controlla", methods=["POST"])
def controlla():
    d = request.get_json()
    query = f"{d['nome']} {d.get('numero','')} {d.get('serie','')} pokemon".strip()
    try:
        prezzi = prezzi_vinted(query)
    except Exception as e:
        return jsonify({"errore": f"Vinted non ha risposto: {e}"}), 502
    if len(prezzi) < 3:
        return jsonify({"errore": "Troppi pochi annunci per un prezzo affidabile."}), 404
    mediana = statistics.median(prezzi)
    mio = float(d["prezzo"])
    limite = mediana * SOGLIA
    return jsonify({
        "query": query,
        "annunci": len(prezzi),
        "mediana": round(mediana, 2),
        "limite60": round(limite, 2),
        "percentuale": round(mio / mediana * 100, 1),
        "compra": mio <= limite,
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
