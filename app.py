from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import json
import os

app = Flask(__name__)
app.secret_key = 'super_secret_key'  # Needed for session
FEEDBACK_FILE = 'feedback_data.json'


# Load feedbacks
def load_feedbacks():
    if not os.path.exists(FEEDBACK_FILE):
        return []
    try:
        with open(FEEDBACK_FILE, 'r') as file:
            return json.load(file)
    except json.JSONDecodeError:
        return []


# Save feedbacks
def save_feedbacks(feedbacks):
    with open(FEEDBACK_FILE, 'w') as file:
        json.dump(feedbacks, file, indent=2)


# Home Page
@app.route('/')
def index():
    return render_template('index.html')


# Submit Feedback
@app.route('/submit', methods=['POST'])
def submit_feedback():
    data = request.get_json()
    if not data.get("name") or not data.get("feedback"):
        return jsonify({'error': 'Missing fields'}), 400

    tags = [tag.strip() for tag in data.get("tags", "").split(",") if tag.strip()]

    new_feedback = {
        "name": data["name"],
        "feedback": data["feedback"],
        "rating": int(data.get("rating", 0)),
        "tags": tags,
        "upvotes": 0
    }

    feedbacks = load_feedbacks()
    feedbacks.append(new_feedback)
    save_feedbacks(feedbacks)
    return jsonify({'message': 'Feedback submitted', 'feedback': new_feedback})


# Get all feedbacks
@app.route('/data', methods=['GET'])
def get_feedbacks():
    feedbacks = load_feedbacks()
    return jsonify(feedbacks)


# Upvote feedback
@app.route('/upvote/<int:index>', methods=['POST'])
def upvote_feedback(index):
    feedbacks = load_feedbacks()
    if 0 <= index < len(feedbacks):
        feedbacks[index]["upvotes"] += 1
        save_feedbacks(feedbacks)
        return jsonify({'message': 'Upvoted', 'upvotes': feedbacks[index]["upvotes"]})
    return jsonify({'error': 'Invalid index'}), 400


# Admin Login Page + Login Handler
@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == 'admin' and password == 'admin123':
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            return render_template('admin.html', error="Invalid credentials")

    return render_template('admin.html')


# Admin Dashboard (only accessible if logged in)
@app.route('/dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    feedbacks = load_feedbacks()
    total = len(feedbacks)
    avg_rating = round(sum(f["rating"] for f in feedbacks) / total, 2) if total else 0

    tag_stats = {}
    for fb in feedbacks:
        for tag in fb.get("tags", []):
            tag_stats[tag] = tag_stats.get(tag, 0) + 1

    top_tags = sorted(tag_stats.items(), key=lambda x: x[1], reverse=True)[:5]
    top_feedbacks = sorted(feedbacks, key=lambda x: x.get("upvotes", 0), reverse=True)[:5]

    return render_template(
        'dashboard.html',
        total=total,
        avg_rating=avg_rating,
        top_tags=top_tags,
        top_feedbacks=top_feedbacks
    )


# Admin logout
@app.route('/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('admin_login'))


if __name__ == '__main__':
    app.run(debug=True)
