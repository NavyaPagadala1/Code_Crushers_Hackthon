from __future__ import annotations

import csv
import json
import os
import re
from io import StringIO
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "truthlens-secret-key")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[0-9\s\-()]{7,15}$")

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "fake_news_training.csv"
MODEL_PATH = BASE_DIR / "models" / "fake_news_model.joblib"
USER_DB_PATH = BASE_DIR / "data" / "users.json"
HISTORY_DB_PATH = BASE_DIR / "data" / "history.json"


def load_training_data() -> List[Tuple[str, int]]:
    rows: List[Tuple[str, int]] = []
    with DATA_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append((row["text"], int(row["label"])))
    return rows


def train_model() -> Pipeline:
    rows = load_training_data()
    texts = [text for text, _ in rows]
    labels = [label for _, label in rows]

    pipeline = Pipeline(
        steps=[
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), stop_words="english")),
            ("clf", LogisticRegression(max_iter=2000, class_weight="balanced")),
        ]
    )
    pipeline.fit(texts, labels)
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)
    return pipeline


def get_model() -> Pipeline:
    if MODEL_PATH.exists():
        return joblib.load(MODEL_PATH)
    return train_model()


def load_users() -> Dict[str, Any]:
    if USER_DB_PATH.exists():
        with USER_DB_PATH.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
            if isinstance(data, dict):
                if all(isinstance(value, dict) for value in data.values()):
                    return data
                return {name: {"name": name, "password_hash": password_hash} for name, password_hash in data.items()}
    return {}


def save_users(users: Dict[str, Any]) -> None:
    USER_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with USER_DB_PATH.open("w", encoding="utf-8") as handle:
        json.dump(users, handle, indent=2)


def load_history() -> Dict[str, List[Dict[str, Any]]]:
    if HISTORY_DB_PATH.exists():
        with HISTORY_DB_PATH.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
            if isinstance(data, dict):
                return data
    return {}


def save_history(history: Dict[str, List[Dict[str, Any]]]) -> None:
    HISTORY_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with HISTORY_DB_PATH.open("w", encoding="utf-8") as handle:
        json.dump(history, handle, indent=2)


def get_logged_in_user() -> str | None:
    return session.get("user")


def is_valid_email(email: str) -> bool:
    return bool(email) and bool(EMAIL_RE.match(email))


def is_valid_phone(phone: str) -> bool:
    return bool(phone) and bool(PHONE_RE.match(phone))


@app.route("/")
def index():
    return render_template("index.html", logged_in=bool(get_logged_in_user()))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        phone = (request.form.get("phone") or "").strip()
        password = request.form.get("password") or ""

        if not name or not password:
            return render_template("register.html", error="Please fill the required fields.", logged_in=False)
        if email and not is_valid_email(email):
            return render_template("register.html", error="Please enter a valid email address.", logged_in=False)
        if phone and not is_valid_phone(phone):
            return render_template("register.html", error="Please enter a valid phone number.", logged_in=False)

        users = load_users()
        if any(
            (user.get("name") == name) or (user.get("email") == email) or (user.get("phone") == phone)
            for user in users.values()
            if isinstance(user, dict)
        ):
            return render_template("register.html", error="User already exists.", logged_in=False)

        users[name] = {
            "name": name,
            "email": email,
            "phone": phone,
            "password_hash": generate_password_hash(password),
        }
        save_users(users)
        session["user"] = name
        return redirect(url_for("dashboard"))

    return render_template("register.html", error=None, logged_in=bool(get_logged_in_user()))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        phone = (request.form.get("phone") or "").strip()
        password = request.form.get("password") or ""
        identifier = email or phone

        if not identifier:
            return render_template("login.html", error="Please enter your email or phone number.", logged_in=False)
        if not password:
            return render_template("login.html", error="Please enter your password.", logged_in=False)

        users = load_users()
        matched_user = None
        for username, profile in users.items():
            if not isinstance(profile, dict):
                continue
            if profile.get("email") == identifier or profile.get("phone") == identifier:
                matched_user = (username, profile)
                break

        if matched_user:
            username, profile = matched_user
            stored_hash = profile.get("password_hash", "")
            if stored_hash and check_password_hash(stored_hash, password):
                session["user"] = username
                return redirect(url_for("dashboard"))

        return render_template("login.html", error="Invalid email, phone, or password.", logged_in=False)

    return render_template("login.html", error=None, logged_in=bool(get_logged_in_user()))


@app.route("/login/google")
def login_google():
    return render_template("login.html", error="Google sign-in can be connected in a production version.", logged_in=bool(get_logged_in_user()))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/dashboard")
def dashboard():
    if not get_logged_in_user():
        return redirect(url_for("login"))
    username = get_logged_in_user()
    history = load_history().get(username, [])
    return render_template("dashboard.html", username=username, history=history)


@app.route("/history")
def history_page():
    if not get_logged_in_user():
        return redirect(url_for("login"))
    username = get_logged_in_user()
    history = load_history().get(username, [])
    return render_template("history.html", username=username, history=history)


@app.route("/history/export")
def export_history():
    if not get_logged_in_user():
        return redirect(url_for("login"))

    username = get_logged_in_user()
    history = load_history().get(username, [])

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["label", "confidence", "summary", "sentiment", "text"])
    for item in history:
        writer.writerow([item.get("label", ""), item.get("confidence", ""), item.get("summary", ""), item.get("sentiment", ""), item.get("text", "")])

    response = jsonify({"message": "Export ready"})
    response = app.response_class(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={username}_history.csv"},
    )
    return response


@app.route("/predict", methods=["POST"])
def predict():
    if not get_logged_in_user():
        return jsonify({"error": "Please log in first."}), 401

    payload = request.get_json(silent=True) or {}
    text = (payload.get("text") or "").strip()

    if not text:
        return jsonify({"error": "Please enter some news text."}), 400

    model = get_model()
    prediction = int(model.predict([text])[0])
    probabilities = model.predict_proba([text])[0]
    confidence = round(float(max(probabilities)) * 100, 1)

    lowered = text.lower()
    suspicious_markers = [
        "breaking", "shocking", "urgent", "you won't believe", "exclusive", "secret",
        "conspiracy", "scandal", "viral", "rumor", "fake"
    ]
    evidence_markers = [
        "verified", "according to", "official", "confirmed", "evidence", "research",
        "study", "report", "government", "agency", "independent"
    ]

    suspicious_hits = [m for m in suspicious_markers if m in lowered]
    evidence_hits = [m for m in evidence_markers if m in lowered]

    if prediction == 1:
        label = "Real"
        summary = "The article uses evidence-based wording and a more balanced tone."
        sentiment = "Balanced"
    else:
        label = "Fake"
        summary = "The text contains sensational or emotionally charged language often associated with misinformation."
        sentiment = "Suspicious"

    analysis = {
        "suspicious_markers": suspicious_hits,
        "evidence_markers": evidence_hits,
        "source_score": "Strong" if evidence_hits else "Needs review",
        "emotion_score": "High" if suspicious_hits else "Low",
    }

    history = load_history()
    username = get_logged_in_user()
    history.setdefault(username, []).append(
        {
            "text": text,
            "label": label,
            "confidence": confidence,
            "summary": summary,
            "sentiment": sentiment,
            "analysis": analysis,
        }
    )
    save_history(history)

    return jsonify(
        {
            "label": label,
            "confidence": confidence,
            "summary": summary,
            "sentiment": sentiment,
            "analysis": analysis,
        }
    )


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
