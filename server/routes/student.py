"""
学生端接口
GET  /api/student/courses → 选课列表（含是否已评价）
POST /api/student/submit  → 提交评价（学号 SHA256 哈希存储，匿名）
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import User, Course, Enrollment, Questionnaire, Response
from services.ollama import analyze_sentiment
from utils.auth import role_required
from utils.security import hash_student

student_bp = Blueprint("student", __name__, url_prefix="/api/student")

# 5 个评分维度字段
DIMENSIONS = ["teaching_method", "course_content", "homework", "interaction", "overall"]


def _current_student_hash():
    """根据当前登录学生计算匿名学号哈希"""
    user = User.query.get(int(get_jwt_identity()))
    return hash_student(user.username)


@student_bp.route("/courses", methods=["GET"])
@role_required("student")
def list_courses():
    """
    返回当前学生选修的课程列表，并标注每门课：
    - questionnaire_id：当前可评价问卷（无则 null）
    - is_open：问卷是否开放
    - evaluated：该生是否已提交
    """
    user_id = int(get_jwt_identity())
    student_hash = _current_student_hash()

    enrollments = Enrollment.query.filter_by(student_id=user_id).all()
    course_ids = [e.course_id for e in enrollments]
    courses = Course.query.filter(Course.id.in_(course_ids)).all() if course_ids else []

    # 该生已提交过的问卷 id 集合
    submitted_qids = {
        r.questionnaire_id
        for r in Response.query.filter_by(student_hash=student_hash).all()
    }

    result = []
    for c in courses:
        # 取该课最新的、激活的问卷
        q = (
            Questionnaire.query
            .filter_by(course_id=c.id, is_active=True)
            .order_by(Questionnaire.id.desc())
            .first()
        )
        item = c.to_dict()
        item["questionnaire_id"] = q.id if q else None
        item["is_open"] = q.is_open() if q else False
        item["evaluated"] = bool(q and q.id in submitted_qids)
        result.append(item)

    return jsonify({"code": 0, "courses": result})


@student_bp.route("/submit", methods=["POST"])
@role_required("student")
def submit():
    """
    提交评价
    请求体：
    {
        "questionnaire_id": 1,
        "teaching_method": 5, "course_content": 4, "homework": 4,
        "interaction": 5, "overall": 5,
        "comment": "老师讲解清晰"
    }
    """
    data = request.get_json(silent=True) or {}
    questionnaire_id = data.get("questionnaire_id")

    # ---------- 问卷校验 ----------
    q = Questionnaire.query.get(questionnaire_id)
    if not q:
        return jsonify({"code": 404, "msg": "问卷不存在"}), 404
    if not q.is_open():
        return jsonify({"code": 403, "msg": "当前不在评价开放时间内"}), 403

    # ---------- 选课校验：必须选了该问卷对应的课 ----------
    user_id = int(get_jwt_identity())
    enrolled = Enrollment.query.filter_by(student_id=user_id, course_id=q.course_id).first()
    if not enrolled:
        return jsonify({"code": 403, "msg": "您未选修该课程，无法评价"}), 403

    # ---------- 分数校验（1-5 整数） ----------
    scores = {}
    for key in DIMENSIONS:
        v = data.get(key)
        if not isinstance(v, int) or not (1 <= v <= 5):
            return jsonify({"code": 400, "msg": f"维度 {key} 必须为 1-5 的整数"}), 400
        scores[key] = v

    # ---------- 写入（匿名） ----------
    comment = (data.get("comment") or "").strip()
    # 提交时尽力做情感分析；Ollama 不可用时返回 None，不影响提交，
    # 之后可由管理员通过批量接口补全。
    sentiment = analyze_sentiment(comment) if comment else None

    resp = Response(
        questionnaire_id=questionnaire_id,
        student_hash=_current_student_hash(),
        comment=comment,
        sentiment=sentiment,
        **scores,
    )
    db.session.add(resp)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"code": 409, "msg": "您已评价过该课程，不可重复提交"}), 409

    return jsonify({"code": 0, "msg": "提交成功", "id": resp.id}), 201


@student_bp.route("/submissions", methods=["GET"])
@role_required("student")
def my_submissions():
    """
    查看自己的提交记录。
    通过学号哈希匹配，学生能看到自己评过哪些课、评了什么，
    但数据库并未存储「学生 -> 评价」的明文关联，仍保持匿名。
    """
    student_hash = _current_student_hash()
    responses = (
        Response.query
        .filter_by(student_hash=student_hash)
        .order_by(Response.submitted_at.desc())
        .all()
    )

    # 预取问卷与课程，拼出课程名
    q_map = {q.id: q for q in Questionnaire.query.all()}
    c_map = {c.id: c for c in Course.query.all()}

    result = []
    for r in responses:
        q = q_map.get(r.questionnaire_id)
        course = c_map.get(q.course_id) if q else None
        result.append({
            "id": r.id,
            "course_name": course.name if course else "",
            "semester": course.semester if course else "",
            "scores": {
                "teaching_method": r.teaching_method,
                "course_content": r.course_content,
                "homework": r.homework,
                "interaction": r.interaction,
                "overall": r.overall,
            },
            "comment": r.comment,
            "sentiment": r.sentiment,
            "submitted_at": r.submitted_at.isoformat(),
        })

    return jsonify({"code": 0, "submissions": result})
