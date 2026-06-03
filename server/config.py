"""
全局配置
通过环境变量可覆盖敏感项（生产环境务必覆盖 JWT_SECRET_KEY 与 HASH_SALT）。
"""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # ---------- 数据库（SQLite，文件位于 server/instance/app.db） ----------
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "instance", "app.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ---------- JWT ----------
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-secret-change-me")
    JWT_ACCESS_TOKEN_EXPIRES = 8 * 60 * 60  # 8 小时

    # ---------- 学号哈希盐 ----------
    # 用于对学号做加盐 SHA-256，匿名且防止彩虹表反推
    HASH_SALT = os.environ.get("HASH_SALT", "course-eval-salt-2026")

    # ---------- Ollama ----------
    OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen:7b")
    OLLAMA_TIMEOUT = 60
