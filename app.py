from flask import Flask, request, jsonify, render_template
from review_agent import review_spending
import csv
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route("/")
def home():
    return render_template("review_agent_index.html")

@app.route("/review", methods=["POST"])
def handle_review():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            entries = list(reader)
    finally:
        os.remove(filepath)

    if not entries:
        return jsonify({"error": "The uploaded file has no entries to review"}), 400

    result = review_spending(entries)
    return jsonify(result)

if __name__ == "__main__":
    app.run(debug=True, port=5003)