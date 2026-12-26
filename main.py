import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

DB_PATH = Path(__file__).parent / "articles.db"


# ---------- DB ----------
@contextmanager
def open_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def create_table():
    with open_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                title     TEXT NOT NULL,
                content   TEXT NOT NULL,
                author    TEXT NOT NULL,
                category  TEXT NOT NULL,
                createdAt TEXT NOT NULL,
                updatedAt TEXT NOT NULL
            )
        """)


create_table()
app = FastAPI()

# ---------- 입력 검증 ----------
class ArticleInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=100)
    content: str = Field(min_length=1, max_length=5000)
    author: str = Field(min_length=1, max_length=30)
    category: Literal["TECH", "SOCIETY", "CULTURE"]

    @field_validator("title", "content", "author")
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError("공백만 입력할 수 없습니다.")
        return value

# ---------- 오류 응답 ----------
def error_response(status, code, message):
    return JSONResponse(status_code=status, content={"error": code, "message": message})


def not_found():
    return error_response(404, "ARTICLE_NOT_FOUND", "해당 기사를 찾을 수 없습니다.")

@app.exception_handler(RequestValidationError)
def handle_validation_error(request: Request, exc: RequestValidationError):
    first = exc.errors()[0]
    field = first["loc"][-1]
    return error_response(400, "VALIDATION_ERROR", f"{field}: {first['msg']}")

# ---------- API ----------
def find_article(conn, article_id):
    row = conn.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
    return dict(row) if row else None


@app.get("/api/articles")
def list_articles():
    with open_db() as conn:
        rows = conn.execute("SELECT * FROM articles ORDER BY id DESC").fetchall()
    articles = [dict(row) for row in rows]
    return {"articles": articles, "total": len(articles)}


@app.get("/api/articles/{article_id}")
def get_article(article_id: int):
    with open_db() as conn:
        article = find_article(conn, article_id)
    return article or not_found()

@app.post("/api/articles", status_code=201)
def create_article(data: ArticleInput):
    with open_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO articles (title, content, author, category, createdAt, updatedAt)
            VALUES (?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'), strftime('%Y-%m-%dT%H:%M:%fZ','now'))
            """,
            (data.title, data.content, data.author, data.category),
        )
        return find_article(conn, cursor.lastrowid)

@app.put("/api/articles/{article_id}")
def update_article(article_id: int, data: ArticleInput):
    with open_db() as conn:
        cursor = conn.execute(
            """
            UPDATE articles
            SET title = ?, content = ?, author = ?, category = ?,
                updatedAt = strftime('%Y-%m-%dT%H:%M:%fZ','now')
            WHERE id = ?
            """,
            (data.title, data.content, data.author, data.category, article_id),
        )
        if cursor.rowcount == 0:
            return not_found()
        return find_article(conn, article_id)

@app.delete("/api/articles/{article_id}")
def delete_article(article_id: int):
    with open_db() as conn:
        cursor = conn.execute("DELETE FROM articles WHERE id = ?", (article_id,))
        if cursor.rowcount == 0:
            return not_found()
    return Response(status_code=204)