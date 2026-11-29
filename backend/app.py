from pathlib import Path

from flask import Flask, jsonify
from sqlalchemy import event
from models import Task, db

app = Flask(__name__)
app.json.ensure_ascii = False
app.json.compact = False
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///taskflow.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)


def enable_foreign_keys(connection, connection_record):
    # SQLite enforces foreign keys separately for each connection.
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


@app.get("/tasks")
def get_tasks():
    tasks = Task.query.order_by(Task.id).all()
    return jsonify([
        {
            "id": task.id,
            "title": task.title,
            "status": task.status,
            "project_id": task.project_id,
        }
        for task in tasks
    ])


if __name__ == "__main__":
    app.run(host="127.0.0.1", debug=True)
