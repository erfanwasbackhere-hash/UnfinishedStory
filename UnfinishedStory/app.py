import datetime
import uuid
from flask import Flask, request, session, render_template, redirect, url_for, jsonify
from database import init_db, get_db, create_room, join_room
from questions import PERSIAN_QUESTIONS

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'

START_DATE = datetime.date(2026, 6, 13)


def get_today_question_index():
    """Return the question index for today, cycling through the bank."""
    days_passed = (datetime.date.today() - START_DATE).days
    if days_passed < 0:
        days_passed = 0
    return days_passed % len(PERSIAN_QUESTIONS)


def get_user_id():
    if 'user_id' not in session:
        session['user_id'] = str(uuid.uuid4())
    return session['user_id']


@app.before_request
def ensure_user():
    get_user_id()


@app.route('/')
def home():
    return render_template('home.html')


@app.route('/create', methods=['POST'])
def create():
    user_id = get_user_id()
    code = create_room(user_id)
    return redirect(url_for('room', code=code))


@app.route('/join', methods=['POST'])
def join():
    code = request.form.get('code', '').strip().upper()
    user_id = get_user_id()
    if join_room(code, user_id):
        return redirect(url_for('room', code=code))
    return 'Room not found or full.', 404


@app.route('/room/<code>')
def room(code):
    user_id = get_user_id()
    db = get_db()
    room_row = db.execute('SELECT * FROM rooms WHERE code = ?', (code,)).fetchone()
    if not room_row:
        return 'Room not found.', 404

    is_giver = (room_row['giver_id'] == user_id)
    is_receiver = (room_row['receiver_id'] == user_id)
    if not (is_giver or is_receiver):
        if room_row['receiver_id'] is None:
            join_room(code, user_id)
            is_receiver = True
        else:
            return 'Room full.', 403

    question_idx = get_today_question_index()
    question = PERSIAN_QUESTIONS[question_idx]

    user_answer = db.execute(
        'SELECT answer_text FROM answers '
        'WHERE room_code = ? AND user_id = ? AND question_index = ?',
        (code, user_id, question_idx)
    ).fetchone()

    other_id = room_row['giver_id'] if is_receiver else room_row['receiver_id']
    other_answer = None
    if other_id:
        other_answer = db.execute(
            'SELECT answer_text FROM answers '
            'WHERE room_code = ? AND user_id = ? AND question_index = ?',
            (code, other_id, question_idx)
        ).fetchone()

    both_answered = (
        (user_answer is not None) and (other_answer is not None)
    ) if other_id else False

    db.close()

    return render_template(
        'room.html',
        code=code,
        question=question,
        question_idx=question_idx,
        user_answer=user_answer,
        other_answer=other_answer,
        both_answered=both_answered,
    )


@app.route('/answer', methods=['POST'])
def answer():
    data = request.get_json()
    code = data['code']
    question_idx = data['question_idx']
    answer_text = data['answer']
    user_id = get_user_id()
    db = get_db()
    existing = db.execute(
        'SELECT id FROM answers '
        'WHERE room_code = ? AND user_id = ? AND question_index = ?',
        (code, user_id, question_idx)
    ).fetchone()
    if not existing:
        db.execute(
            'INSERT INTO answers (room_code, user_id, question_index, answer_text) '
            'VALUES (?, ?, ?, ?)',
            (code, user_id, question_idx, answer_text)
        )
        db.commit()
    db.close()
    return jsonify({'status': 'ok'})


if __name__ == '__main__':
    init_db()
    app.run(debug=True)