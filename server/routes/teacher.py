"""
教师端接口
GET /api/teacher/report/{course_id}   → 某门课的统计报告
GET /api/teacher/keywords/{course_id} → 调用 Ollama 提取评语关键词

匿名保护：只返回聚合统计，绝不返回单条评价的提交者信息。
越权保护：教师只能查看自己所授课程。
"""
from collections import defaultdict

from flask import Blueprint, jsonify
from flask_jwt_extended import get_jwt_identity

from models import Course, Questionnaire, Response
from services.ollama import extract_keywords
from utils.auth import role_required

teacher_bp = Blueprint("teacher", __name__, url_prefix="/api/teacher")

DIMENSIONS = ["teaching_method", "course_content", "homework", "interaction", "overall"]


def _check_ownership(course_id):
    """
    校验课程存在且属于当前教师。
    返回 (course, error_response)；error_response 为 None 表示通过。
    """
    course = Course.query.get(course_id)
    if not course:
        return None, (jsonify({"code": 404, "msg": "课程不存在"}), 404)
    if course.teacher_id != int(get_jwt_identity()):
        return None, (jsonify({"code": 403, "msg": "无权查看该课程"}), 403)
    return course, None


def _responses_of_course(course_id):
    """取某门课所有问卷下的全部评价"""
    qids = [q.id for q in Questionnaire.query.filter_by(course_id=course_id).all()]
    if not qids:
        return []
    return Response.query.filter(Response.questionnaire_id.in_(qids)).all()


@teacher_bp.route("/courses", methods=["GET"])
@role_required("teacher")
def my_courses():
    """返回当前教师所授课程，附每门课的评价份数（用于课程列表/看板入口）。"""
    teacher_id = int(get_jwt_identity())
    courses = Course.query.filter_by(teacher_id=teacher_id).all()
    result = []
    for c in courses:
        item = c.to_dict()
        item["response_count"] = len(_responses_of_course(c.id))
        result.append(item)
    return jsonify({"code": 0, "courses": result})


@teacher_bp.route("/report/<int:course_id>", methods=["GET"])
@role_required("teacher")
def report(course_id):
    """
    返回统计报告：
    - total_responses：评价份数
    - dimensions：5 维度平均分
    - distribution：总体满意度 1-5 分人数分布
    - trend：同名课程历年「总体满意度」均分趋势（按学期）
    """
    course, err = _check_ownership(course_id)
    if err:
        return err

    responses = _responses_of_course(course_id)
    total = len(responses)

    # 维度平均分
    dimensions = {}
    if total:
        for key in DIMENSIONS:
            dimensions[key] = round(sum(getattr(r, key) for r in responses) / total, 2)
    else:
        dimensions = {key: 0 for key in DIMENSIONS}

    # 总体满意度分布（1-5）
    distribution = {str(i): 0 for i in range(1, 6)}
    for r in responses:
        distribution[str(r.overall)] += 1

    # 历年趋势：所有同名课程，按学期聚合总体满意度
    trend = _build_trend(course.name)

    return jsonify({
        "code": 0,
        "course_name": course.name,
        "semester": course.semester,
        "total_responses": total,
        "dimensions": dimensions,
        "distribution": distribution,
        "sentiment": _sentiment_counts(responses),
        "trend": trend,
    })


def _sentiment_counts(responses):
    """统计情感分布；未分析（sentiment 为 None）的不计入三类。"""
    counts = {"positive": 0, "neutral": 0, "negative": 0}
    for r in responses:
        if r.sentiment in counts:
            counts[r.sentiment] += 1
    return counts


def _build_trend(course_name):
    """按学期聚合同名课程的总体满意度均分，用于趋势折线图"""
    same_courses = Course.query.filter_by(name=course_name).all()
    sem_scores = defaultdict(list)
    for c in same_courses:
        for r in _responses_of_course(c.id):
            sem_scores[c.semester].append(r.overall)

    trend = [
        {"semester": sem, "overall": round(sum(v) / len(v), 2)}
        for sem, v in sem_scores.items() if v
    ]
    # 按学期名排序（如 2023春/2023秋/2024春，字符串排序基本符合时间顺序）
    trend.sort(key=lambda x: x["semester"])
    return trend


@teacher_bp.route("/dashboard/<int:course_id>", methods=["GET"])
@role_required("teacher")
def dashboard(course_id):
    """
    数据看板聚合接口：一次性返回前端 Dashboard 所需的全部数据，
    返回结构严格匹配前端契约：
    {
        "course_name", "total_responses",
        "dimensions": {teaching_method, course_content, homework, interaction, overall},
        "sentiment":  {positive, neutral, negative},
        "keywords":   ["讲解清晰", ...],          # 字符串数组，按热度降序
        "trend":      [{"semester", "overall"}, ...]
    }
    """
    course, err = _check_ownership(course_id)
    if err:
        return err

    responses = _responses_of_course(course_id)
    total = len(responses)

    dimensions = {
        key: (round(sum(getattr(r, key) for r in responses) / total, 2) if total else 0)
        for key in DIMENSIONS
    }

    # 关键词：Ollama 提取后只取词本身（前端按数组顺序推断热度）
    comments = [r.comment for r in responses if r.comment]
    keywords_list = [k["word"] for k in extract_keywords(comments, topn=15)]

    return jsonify({
        "code": 0,
        "course_name": course.name,
        "total_responses": total,
        "dimensions": dimensions,
        "sentiment": _sentiment_counts(responses),
        "keywords": keywords_list,
        "trend": _build_trend(course.name),
    })


@teacher_bp.route("/keywords/<int:course_id>", methods=["GET"])
@role_required("teacher")
def keywords(course_id):
    """
    调用 Ollama（qwen:7b）从该课全部评语中提取高频关键词。
    返回 [{"word": 词, "count": 权重}, ...]，可直接用于前端词云。
    Ollama 不可用时自动降级为 jieba 词频统计。
    """
    course, err = _check_ownership(course_id)
    if err:
        return err

    comments = [r.comment for r in _responses_of_course(course_id) if r.comment]
    keywords_list = extract_keywords(comments, topn=15)
    return jsonify({"code": 0, "course_name": course.name, "keywords": keywords_list})
