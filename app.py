from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import timedelta, datetime
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret-key'  # change for production
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'portal.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Models
class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    subtitle = db.Column(db.String(360))
    description = db.Column(db.Text)
    audience = db.Column(db.String(255))
    prerequisites = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    lessons = db.relationship('Lesson', backref='course', cascade='all, delete-orphan', lazy=True)

class Lesson(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    synopsis = db.Column(db.Text)
    duration_minutes = db.Column(db.Integer, default=0)
    difficulty = db.Column(db.String(64))
    learning_objectives = db.Column(db.Text)
    prerequisites = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    assignments = db.relationship('Assignment', backref='lesson', cascade='all, delete-orphan', lazy=True)
    resources = db.relationship('Resource', backref='lesson', cascade='all, delete-orphan', lazy=True)

class Assignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey('lesson.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    due_date = db.Column(db.DateTime, nullable=True)

class Resource(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey('lesson.id'), nullable=False)
    title = db.Column(db.String(200))
    url = db.Column(db.String(500))
    notes = db.Column(db.Text)

# Helper: create sample data if DB empty
def seed_data():
    if Course.query.count() > 0:
        return
    c1 = Course(
        title="Intro to Web Development",
        subtitle="Build modern web apps with Flask",
        description="Learn HTML, CSS, Python and Flask with hands-on projects.",
        audience="Beginners who know basic Python",
        prerequisites="Basic Python syntax, text editor"
    )
    db.session.add(c1)
    db.session.commit()

    l1 = Lesson(
        course_id=c1.id,
        title="Setup & Hello Flask",
        synopsis="Install, structure project, create your first route.",
        duration_minutes=25,
        difficulty="Beginner",
        learning_objectives="Set up Flask project; create routes; render templates",
        prerequisites="Python installed"
    )
    db.session.add(l1)
    db.session.commit()

    a1 = Assignment(
        lesson_id=l1.id,
        title="Create a Hello Flask app",
        description="Create a Flask app with a single route that returns 'Hello World'.",
        due_date=datetime.utcnow() + timedelta(days=7)
    )
    db.session.add(a1)

    r1 = Resource(
        lesson_id=l1.id,
        title="Flask Quickstart",
        url="https://flask.palletsprojects.com/en/latest/quickstart/",
        notes="Official Flask quickstart guide"
    )
    db.session.add(r1)
    db.session.commit()

# Routes

@app.before_request
def init_db_once():
    if not hasattr(app, '_db_initialized'):
        db.create_all()
        seed_data()
        app._db_initialized = True

@app.route('/')
def index():
    courses = Course.query.order_by(Course.created_at.desc()).all()
    return render_template('index.html', courses=courses)

@app.route('/course/add', methods=['GET','POST'])
def add_course():
    if request.method == 'POST':
        title = request.form['title'].strip()
        subtitle = request.form.get('subtitle','').strip()
        description = request.form.get('description','').strip()
        audience = request.form.get('audience','').strip()
        prerequisites = request.form.get('prerequisites','').strip()
        if not title:
            flash("Title is required", "danger")
            return redirect(url_for('add_course'))
        c = Course(title=title, subtitle=subtitle, description=description, audience=audience, prerequisites=prerequisites)
        db.session.add(c)
        db.session.commit()
        flash("Course added.", "success")
        return redirect(url_for('index'))
    return render_template('add_course.html')

@app.route('/course/<int:course_id>')
def course_detail(course_id):
    course = Course.query.get_or_404(course_id)
    lessons = Lesson.query.filter_by(course_id=course.id).order_by(Lesson.created_at.asc()).all()
    return render_template('course.html', course=course, lessons=lessons)

@app.route('/course/<int:course_id>/lesson/add', methods=['GET','POST'])
def add_lesson(course_id):
    course = Course.query.get_or_404(course_id)
    if request.method == 'POST':
        title = request.form['title'].strip()
        synopsis = request.form.get('synopsis','').strip()
        duration = int(request.form.get('duration_minutes') or 0)
        difficulty = request.form.get('difficulty','').strip()
        learning_objectives = request.form.get('learning_objectives','').strip()
        prerequisites = request.form.get('prerequisites','').strip()
        if not title:
            flash("Lesson title required", "danger")
            return redirect(url_for('add_lesson', course_id=course.id))
        l = Lesson(course_id=course.id, title=title, synopsis=synopsis, duration_minutes=duration,
                   difficulty=difficulty, learning_objectives=learning_objectives, prerequisites=prerequisites)
        db.session.add(l)
        db.session.commit()
        flash("Lesson added.", "success")
        return redirect(url_for('course_detail', course_id=course.id))
    return render_template('add_lesson.html', course=course)

@app.route('/lesson/<int:lesson_id>')
def lesson_detail(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    assignments = Assignment.query.filter_by(lesson_id=lesson.id).order_by(Assignment.due_date.asc().nulls_last()).all()
    resources = Resource.query.filter_by(lesson_id=lesson.id).all()
    return render_template('lesson.html', lesson=lesson, assignments=assignments, resources=resources)

@app.route('/lesson/<int:lesson_id>/assignment/add', methods=['POST'])
def add_assignment(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    title = request.form.get('title','').strip()
    description = request.form.get('description','').strip()
    due_date_str = request.form.get('due_date','').strip()
    due = None
    if due_date_str:
        try:
            due = datetime.fromisoformat(due_date_str)
        except ValueError:
            flash("Invalid date format. Use YYYY-MM-DD or full ISO8601.", "danger")
            return redirect(url_for('lesson_detail', lesson_id=lesson.id))
    if not title:
        flash("Assignment title required", "danger")
        return redirect(url_for('lesson_detail', lesson_id=lesson.id))
    a = Assignment(lesson_id=lesson.id, title=title, description=description, due_date=due)
    db.session.add(a)
    db.session.commit()
    flash("Assignment added.", "success")
    return redirect(url_for('lesson_detail', lesson_id=lesson.id))

@app.route('/lesson/<int:lesson_id>/resource/add', methods=['POST'])
def add_resource(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    title = request.form.get('title','').strip()
    url = request.form.get('url','').strip()
    notes = request.form.get('notes','').strip()
    if not title:
        flash("Resource title required", "danger")
        return redirect(url_for('lesson_detail', lesson_id=lesson.id))
    r = Resource(lesson_id=lesson.id, title=title, url=url, notes=notes)
    db.session.add(r)
    db.session.commit()
    flash("Resource added.", "success")
    return redirect(url_for('lesson_detail', lesson_id=lesson.id))

# Simple delete endpoints (for demo only)
@app.route('/course/<int:course_id>/delete', methods=['POST'])
def delete_course(course_id):
    c = Course.query.get_or_404(course_id)
    db.session.delete(c)
    db.session.commit()
    flash("Course deleted.", "info")
    return redirect(url_for('index'))

@app.route('/lesson/<int:lesson_id>/delete', methods=['POST'])
def delete_lesson(lesson_id):
    l = Lesson.query.get_or_404(lesson_id)
    cid = l.course_id
    db.session.delete(l)
    db.session.commit()
    flash("Lesson deleted.", "info")
    return redirect(url_for('course_detail', course_id=cid))
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_data()
    app.run(debug=True)