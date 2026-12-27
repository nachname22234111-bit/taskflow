import logging
from pathlib import Path

from flask import Flask, jsonify, request
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError
from models import Comment, Project, Task, db
from auth import auth_bp, bcrypt

PROJECT_ROOT = Path(__file__).resolve().parent.parent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler(PROJECT_ROOT / "app.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

app = Flask(__name__, instance_path=str(PROJECT_ROOT / "instance"))
app.logger.info("TaskFlow started")
app.json.ensure_ascii = False
app.json.compact = False
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///taskflow.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"hide_parameters": True}
db.init_app(app)
bcrypt.init_app(app)
app.register_blueprint(auth_bp)


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "not found"}), 404


@app.errorhandler(500)
def server_error(error):
    app.logger.error("Unhandled server error")
    return jsonify({"error": "internal server error"}), 500


def enable_foreign_keys(connection, connection_record):
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA recursive_triggers = OFF")


def init_database():
    with app.app_context():
        event.listen(db.engine, "connect", enable_foreign_keys)
        db.create_all()
        script = Path(__file__).with_name("schema.sql").read_text(
            encoding="utf-8"
        )
        connection = db.engine.raw_connection()
        try:
            connection.executescript(script)
            connection.commit()
        finally:
            connection.close()


init_database()

ALLOWED_STATUSES = {"open", "in_progress", "done"}


def task_to_dict(task):
    return {
        "id": task.id,
        "title": task.title,
        "status": task.status,
        "project_id": task.project_id,
    }


def error(message, status):
    return jsonify({"error": message}), status


def valid_status(value):
    return isinstance(value, str) and value in ALLOWED_STATUSES


def project_exists(value):
    return (
        type(value) is int
        and 0 < value <= 9223372036854775807
        and db.session.get(Project, value) is not None
    )


@app.get("/tasks")
def get_tasks():
    tasks = Task.query.order_by(Task.id).all()
    return jsonify([task_to_dict(task) for task in tasks])


@app.get("/tasks/<int:task_id>")
def get_task(task_id):
    task = db.session.get(Task, task_id) if task_id <= 9223372036854775807 else None
    if task is None:
        return error("task not found", 404)
    return jsonify(task_to_dict(task))


@app.post("/tasks")
def create_task():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("title"), str):
        return error("title is required", 400)
    title = data["title"].strip()
    status = data.get("status", "open")
    project_id = data.get("project_id")
    if not title:
        return error("title is required", 400)
    if len(title) > 200:
        return error("title is too long", 400)
    if not valid_status(status):
        return error("invalid status", 400)
    if not project_exists(project_id):
        return error("project not found", 400)
    task = Task(title=title, status=status, project_id=project_id)
    db.session.add(task)
    db.session.commit()
    return jsonify(task_to_dict(task)), 201


@app.put("/tasks/<int:task_id>")
def update_task(task_id):
    task = db.session.get(Task, task_id) if task_id <= 9223372036854775807 else None
    if task is None:
        return error("task not found", 404)
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return error("JSON body is required", 400)
    # Validate all supplied values before changing the object.
    if "title" in data:
        if not isinstance(data["title"], str) or not data["title"].strip():
            return error("title must not be empty", 400)
        if len(data["title"].strip()) > 200:
            return error("title is too long", 400)
    if "status" in data and not valid_status(data["status"]):
        return error("invalid status", 400)
    if "project_id" in data and not project_exists(data["project_id"]):
        return error("project not found", 400)
    if "title" in data:
        task.title = data["title"].strip()
    if "status" in data:
        task.status = data["status"]
    if "project_id" in data:
        task.project_id = data["project_id"]
    db.session.commit()
    return jsonify(task_to_dict(task))


@app.delete("/tasks/<int:task_id>")
def delete_task(task_id):
    task = db.session.get(Task, task_id) if task_id <= 9223372036854775807 else None
    if task is None:
        return error("task not found", 404)
    db.session.delete(task)
    db.session.commit()
    return "", 204


@app.post("/projects")
def create_project():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("name"), str):
        return error("name is required", 400)
    name = data["name"].strip()
    if not name or len(name) > 120:
        return error("name must contain 1-120 characters", 400)
    project = Project(name=name)
    db.session.add(project)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error("project name already exists", 409)
    return jsonify({"id": project.id, "name": project.name}), 201


@app.get("/projects/<int:project_id>/tasks")
def project_tasks(project_id):
    project = db.session.get(Project, project_id) if project_id <= 9223372036854775807 else None
    if project is None:
        return error("project not found", 404)
    return jsonify([task_to_dict(task) for task in project.tasks])


@app.post("/tasks/<int:task_id>/comments")
def add_comment(task_id):
    task = db.session.get(Task, task_id) if task_id <= 9223372036854775807 else None
    if task is None:
        return error("task not found", 404)
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("text"), str):
        return error("text is required", 400)
    text = data["text"].strip()
    if not text or len(text) > 300:
        return error("text must contain 1-300 characters", 400)
    comment = Comment(text=text, task_id=task_id)
    db.session.add(comment)
    db.session.commit()
    return jsonify({"id": comment.id, "text": comment.text}), 201


@app.get("/tasks/<int:task_id>/comments")
def get_comments(task_id):
    task = db.session.get(Task, task_id) if task_id <= 9223372036854775807 else None
    if task is None:
        return error("task not found", 404)
    return jsonify([{"id": c.id, "text": c.text} for c in task.comments])


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=False)
