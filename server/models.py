"""
数据库模型（SQLAlchemy）

表结构严格对应需求：
- users          用户（学生/教师/管理员）
- courses        课程
- enrollments    选课关系
- questionnaires 问卷周期（开放/截止时间）
- responses      评价提交（匿名，存学号哈希）
"""
from datetime import datetime

from extensions import db


class User(db.Model):
    """用户表：role 区分 student / teacher / admin"""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(16), nullable=False, default="student")
    name = db.Column(db.String(64), nullable=False)

    def to_dict(self):
        return {"id": self.id, "username": self.username, "role": self.role, "name": self.name}


class Course(db.Model):
    """课程表"""
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    semester = db.Column(db.String(32), nullable=False)  # 如 "2024春"

    teacher = db.relationship("User", backref="courses")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "teacher_id": self.teacher_id,
            "teacher_name": self.teacher.name if self.teacher else "",
            "semester": self.semester,
        }


class Enrollment(db.Model):
    """选课关系表"""
    __tablename__ = "enrollments"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("student_id", "course_id", name="uq_enrollment"),
    )


class Questionnaire(db.Model):
    """问卷周期：管理员为某门课配置开放/截止时间"""
    __tablename__ = "questionnaires"

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    open_time = db.Column(db.DateTime, nullable=False)
    close_time = db.Column(db.DateTime, nullable=False)
    is_active = db.Column(db.Boolean, default=True)

    course = db.relationship("Course", backref="questionnaires")

    def is_open(self):
        """当前是否处于可评价区间内"""
        now = datetime.utcnow()
        return self.is_active and self.open_time <= now <= self.close_time

    def to_dict(self):
        return {
            "id": self.id,
            "course_id": self.course_id,
            "open_time": self.open_time.isoformat(),
            "close_time": self.close_time.isoformat(),
            "is_active": self.is_active,
            "is_open": self.is_open(),
        }


class Response(db.Model):
    """
    评价提交表（匿名）
    student_hash = SHA256(salt + 学号)，仅用于防重复，不可反推真实学号。
    """
    __tablename__ = "responses"

    id = db.Column(db.Integer, primary_key=True)
    questionnaire_id = db.Column(db.Integer, db.ForeignKey("questionnaires.id"), nullable=False, index=True)
    student_hash = db.Column(db.String(64), nullable=False, index=True)

    # 5 个维度评分（1-5）
    teaching_method = db.Column(db.Integer, nullable=False)
    course_content = db.Column(db.Integer, nullable=False)
    homework = db.Column(db.Integer, nullable=False)
    interaction = db.Column(db.Integer, nullable=False)
    overall = db.Column(db.Integer, nullable=False)

    comment = db.Column(db.Text, default="")
    # AI 情感分析结果：positive / neutral / negative；None 表示尚未分析（或无评语）
    sentiment = db.Column(db.String(16), nullable=True)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        # 同一问卷同一学号哈希只能提交一次 -> 防重复、评后不可改
        db.UniqueConstraint("questionnaire_id", "student_hash", name="uq_response_once"),
    )
