from flask import Flask, render_template, request, jsonify
from pathlib import Path
from werkzeug.utils import secure_filename
import json
import uuid

import database
from detector import detect_defects

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "uploads"

UPLOAD_FOLDER.mkdir(exist_ok=True)

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/user")
def user():
    return render_template("user.html")


@app.route("/track")
def track():
    return render_template("track.html")


@app.route("/staff")
def staff():
    return render_template("staff.html")


@app.route("/api/complaints", methods=["GET"])
def list_complaints():
    return jsonify(database.get_complaints())


@app.route("/api/complaints", methods=["POST"])
def submit_complaint():

    name = request.form.get("name", "").strip()
    location = request.form.get("location", "").strip()
    description = request.form.get("description", "").strip()

    image = request.files.get("image")

    if not all([name, location, description, image]):
        return jsonify({"error": "All fields are required"}), 400

    if not image.filename or not allowed_file(image.filename):
        return jsonify({"error": "Invalid image format"}), 400

    filename = secure_filename(image.filename)
    filename = f"{uuid.uuid4().hex}_{filename}"

    image_path = UPLOAD_FOLDER / filename
    image.save(image_path)

    try:
        detections = detect_defects(str(image_path))

        if not detections:
            return jsonify({
                "error": "No supported defect detected. Please submit a clearer image."
            }), 422

        best_detection = max(
            detections,
            key=lambda item: item["confidence"]
        )

        defect_type = best_detection["class"]

        complaint = database.create_complaint(
            name=name,
            location=location,
            defect_type=defect_type,
            description=description,
            image_filename=filename,
            confidence=best_detection["confidence"],
            detection_json=json.dumps(detections)
        )

        return jsonify({
            "message": "Complaint submitted successfully",
            "complaint": complaint,
            "detections": detections
        }), 201

    except Exception as error:
        app.logger.exception("Complaint submission failed")
        return jsonify({"error": str(error)}), 500


@app.route("/api/complaints/<complaint_code>", methods=["GET"])
def track_complaint(complaint_code):
    complaint = database.get_complaint(complaint_code)

    if complaint is None:
        return jsonify({"error": "Complaint not found"}), 404

    return jsonify(complaint)


@app.route("/api/complaints/<complaint_code>", methods=["PATCH"])
def change_status(complaint_code):

    data = request.get_json(silent=True) or {}
    status = data.get("status")

    try:
        complaint = database.update_status(
            complaint_code,
            status
        )

        if complaint is None:
            return jsonify({"error": "Complaint not found"}), 404

        return jsonify(complaint)

    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/stats", methods=["GET"])
def stats():
    return jsonify(database.get_dashboard_stats())


@app.route("/uploads/<filename>")
def uploaded_file(filename):
    from flask import send_from_directory
    return send_from_directory(UPLOAD_FOLDER, filename)


if __name__ == "__main__":
    app.run(debug=True)