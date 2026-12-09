import csv
from pathlib import Path
from flask import Flask, jsonify, request

app = Flask(__name__)

CSV_PATH = Path(__file__).resolve().parent / "p4_pincodes.csv"


def load_pincodes(csv_path: Path) -> dict:
    """
    Loads pincode data from CSV into a dict keyed by 6-digit pincode.
    If duplicate pincodes exist (e.g., 411001), the latest row overwrites the earlier one.
    """
    data = {}
    with csv_path.open(mode="r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            pincode = (row.get("pincode") or "").strip()
            if not pincode:
                continue

            city = (row.get("city") or "").strip()
            serviceable = (row.get("serviceable") or "").strip().upper() == "Y"
            cod_flag = (row.get("cod_allowed") or "").strip().upper() == "Y"

            raw_max_cod = (row.get("max_cod") or "").strip()
            try:
                max_cod = float(raw_max_cod) if raw_max_cod != "" else None
            except ValueError:
                max_cod = None

            data[pincode] = {
                "pincode": pincode,
                "city": city,
                "serviceable": serviceable,
                "cod_allowed": cod_flag,
                "max_cod": max_cod,
            }
    return data


PINCODES = load_pincodes(CSV_PATH)


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "service": "Pincode Serviceability API",
        "usage": "/serviceability?pincode=560020&cod_amount=1200",
        "sample_urls": [
            "/serviceability?pincode=560020&cod_amount=1200",
            "/serviceability?pincode=560020&cod_amount=6000",
            "/serviceability?pincode=560023&cod_amount=500",
            "/serviceability?pincode=411001&cod_amount=500",
            "/serviceability?pincode=411045&cod_amount=500",
        ],
    })


@app.route("/serviceability", methods=["GET"])
def check_serviceability():
    pincode = (request.args.get("pincode") or "").strip()
    cod_amount_raw = request.args.get("cod_amount", "0").strip()

    # 1. Validate pincode format (6-digit Indian postal code)
    if not (pincode.isdigit() and len(pincode) == 6):
        return jsonify({
            "pincode": pincode,
            "serviceable": False,
            "cod_allowed": False,
            "reason": "Invalid pincode. Must be a 6-digit Indian postal code.",
        }), 400

    # 2. Validate cod_amount
    try:
        cod_amount = float(cod_amount_raw) if cod_amount_raw != "" else 0.0
    except ValueError:
        return jsonify({
            "pincode": pincode,
            "serviceable": False,
            "cod_allowed": False,
            "reason": "Invalid cod_amount. Must be a valid number.",
        }), 400

    if cod_amount < 0:
        return jsonify({
            "pincode": pincode,
            "serviceable": False,
            "cod_allowed": False,
            "reason": "Invalid cod_amount. Amount cannot be negative.",
        }), 400

    # 3. Lookup pincode
    record = PINCODES.get(pincode)
    if not record:
        return jsonify({
            "pincode": pincode,
            "serviceable": False,
            "cod_allowed": False,
            "reason": "Pincode is not in our serviceable area.",
        }), 200

    # 4. Check serviceability first (overrides cod_allowed=Y if serviceable=N)
    if not record["serviceable"]:
        return jsonify({
            "pincode": pincode,
            "city": record["city"],
            "serviceable": False,
            "cod_allowed": False,
            "reason": "Delivery is currently not available for this pincode.",
        }), 200

    # 5. Check COD eligibility
    if not record["cod_allowed"]:
        return jsonify({
            "pincode": pincode,
            "city": record["city"],
            "serviceable": True,
            "cod_allowed": False,
            "reason": "Cash on Delivery is not available for this pincode.",
        }), 200

    # 6. Check missing or zero max_cod limit (defensive check for rows like 411045)
    max_cod = record["max_cod"]
    if max_cod is None or max_cod <= 0:
        return jsonify({
            "pincode": pincode,
            "city": record["city"],
            "serviceable": True,
            "cod_allowed": False,
            "reason": "COD limit is not configured for this pincode.",
        }), 200

    # 7. Check COD amount against max_cod
    if cod_amount > max_cod:
        return jsonify({
            "pincode": pincode,
            "city": record["city"],
            "serviceable": True,
            "cod_allowed": False,
            "max_cod": max_cod,
            "reason": f"COD amount ({cod_amount:g}) exceeds the maximum limit of {max_cod:g} for this pincode.",
        }), 200

    # 8. Serviceable and COD allowed
    return jsonify({
        "pincode": pincode,
        "city": record["city"],
        "serviceable": True,
        "cod_allowed": True,
        "max_cod": max_cod,
        "reason": None,
    }), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
