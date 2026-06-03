"""
管理员端接口
GET  /api/admin/courses          → 查看所有课程
POST /api/admin/questionnaire    → 创建/配置问卷周期
GET  /api/admin/export/{course_id} → 导出 Excel 报表
"""
import io
from datetime import datetime

from flask import Blueprint, request, jsonify, send_file
from werkzeug.security import generate_password_hash

from extensions import db
from models import User, Course, Questionnaire, Response
from services.ollama import analyze_sentiment
from utils.auth import role_required

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")

DIMENSIONS = ["teaching_method", "course_content", "homework", "interaction", "overall"]
DIM_LABELS = {
    "teaching_method": "教学方法",
    "course_content": "课程内容",
    "homework": "作业合理性",
    "interaction": "互动质量",
    "overall": "总体满意度",
}


@admin_bp.route("/courses", methods=["GET"])
@role_required("admin")
def all_courses():
    """查看所有课程，附授课教师与评价份数"""
    courses = Course.query.all()
    result = []
    for c in courses:
        qids = [q.id for q in Questionnaire.query.filter_by(course_id=c.id).all()]
        count = (
            Response.query.filter(Response.questionnaire_id.in_(qids)).count()
            if qids else 0
        )
        item = c.to_dict()
        item["response_count"] = count
        result.append(item)
    return jsonify({"code": 0, "courses": result})


@admin_bp.route("/questionnaires", methods=["GET"])
@role_required("admin")
def list_questionnaires():
    """列出所有已配置的问卷周期（附课程名与学期），用于管理端展示。"""
    qs = Questionnaire.query.order_by(Questionnaire.id.desc()).all()
    c_map = {c.id: c for c in Course.query.all()}
    result = []
    for q in qs:
        c = c_map.get(q.course_id)
        item = q.to_dict()
        item["course_name"] = c.name if c else ""
        item["semester"] = c.semester if c else ""
        result.append(item)
    return jsonify({"code": 0, "questionnaires": result})


@admin_bp.route("/questionnaire", methods=["POST"])
@role_required("admin")
def create_questionnaire():
    """
    创建/配置问卷周期
    请求体：
    {
        "course_id": 1,
        "open_time": "2026-06-01T00:00:00",
        "close_time": "2026-06-30T23:59:59",
        "is_active": true
    }
    """
    data = request.get_json(silent=True) or {}

    course_id = data.get("course_id")
    if not Course.query.get(course_id):
        return jsonify({"code": 404, "msg": "课程不存在"}), 404

    # 解析时间
    try:
        open_time = datetime.fromisoformat(data["open_time"])
        close_time = datetime.fromisoformat(data["close_time"])
    except (KeyError, ValueError):
        return jsonify({"code": 400, "msg": "open_time/close_time 格式应为 ISO 时间"}), 400

    if open_time >= close_time:
        return jsonify({"code": 400, "msg": "开放时间必须早于截止时间"}), 400

    q = Questionnaire(
        course_id=course_id,
        open_time=open_time,
        close_time=close_time,
        is_active=data.get("is_active", True),
    )
    db.session.add(q)
    db.session.commit()
    return jsonify({"code": 0, "msg": "问卷周期已创建", "questionnaire": q.to_dict()}), 201


@admin_bp.route("/users", methods=["GET"])
@role_required("admin")
def list_users():
    """查看所有用户，可用 ?role= 过滤。"""
    role = request.args.get("role")
    query = User.query
    if role:
        query = query.filter_by(role=role)
    return jsonify({"code": 0, "users": [u.to_dict() for u in query.all()]})


@admin_bp.route("/users", methods=["POST"])
@role_required("admin")
def create_user():
    """
    创建用户
    请求体：{ "username": "...", "password": "...", "name": "...", "role": "student" }
    """
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    name = (data.get("name") or "").strip()
    role = data.get("role", "student")

    if not username or not password or not name:
        return jsonify({"code": 400, "msg": "username/password/name 均不能为空"}), 400
    if role not in ("student", "teacher", "admin"):
        return jsonify({"code": 400, "msg": "role 非法"}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({"code": 409, "msg": "用户名已存在"}), 409

    user = User(
        username=username,
        password_hash=generate_password_hash(password),
        name=name,
        role=role,
    )
    db.session.add(user)
    db.session.commit()
    return jsonify({"code": 0, "msg": "用户已创建", "user": user.to_dict()}), 201


@admin_bp.route("/analyze-sentiment", methods=["POST"])
@role_required("admin")
def analyze_sentiment_batch():
    """
    批量补全情感分析：对所有「有评语但 sentiment 仍为 None」的评价调用 Ollama。
    可选请求体 { "course_id": 3 } 限定课程；不传则处理全部。
    用于：提交时 Ollama 未启动 / 调用失败的记录的事后补算。
    """
    data = request.get_json(silent=True) or {}
    course_id = data.get("course_id")

    query = Response.query.filter(
        Response.sentiment.is_(None),
        Response.comment != "",
    )
    if course_id:
        qids = [q.id for q in Questionnaire.query.filter_by(course_id=course_id).all()]
        query = query.filter(Response.questionnaire_id.in_(qids or [-1]))

    pending = query.all()
    analyzed = 0
    for r in pending:
        result = analyze_sentiment(r.comment)
        if result:  # 仍失败的保持 None，下次可再试
            r.sentiment = result
            analyzed += 1
    db.session.commit()

    return jsonify({
        "code": 0,
        "msg": "情感分析完成",
        "pending": len(pending),
        "analyzed": analyzed,
    })


@admin_bp.route("/export/<int:course_id>", methods=["GET"])
@role_required("admin")
def export_excel(course_id):
    """
    导出某门课的评价报表为 Excel（.xlsx）。
    含两个工作表：明细（匿名，不含学号哈希）+ 汇总（各维度平均分）。
    """
    # openpyxl 按需导入，避免未安装时影响其它接口
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment

    course = Course.query.get(course_id)
    if not course:
        return jsonify({"code": 404, "msg": "课程不存在"}), 404

    qids = [q.id for q in Questionnaire.query.filter_by(course_id=course_id).all()]
    responses = (
        Response.query.filter(Response.questionnaire_id.in_(qids)).all() if qids else []
    )

    wb = Workbook()

    # 情感英文 -> 中文
    sentiment_cn = {"positive": "正面", "neutral": "中性", "negative": "负面"}

    # ---------- Sheet1：明细 ----------
    ws = wb.active
    ws.title = "评价明细"
    headers = ["序号"] + [DIM_LABELS[k] for k in DIMENSIONS] + ["情感", "评语", "提交时间"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    for idx, r in enumerate(responses, start=1):
        ws.append([
            idx,
            r.teaching_method, r.course_content, r.homework, r.interaction, r.overall,
            sentiment_cn.get(r.sentiment, "未分析"),
            r.comment or "",
            r.submitted_at.strftime("%Y-%m-%d %H:%M:%S"),
        ])

    # ---------- Sheet2：汇总 ----------
    ws2 = wb.create_sheet("统计汇总")
    ws2.append(["课程名称", course.name])
    ws2.append(["学期", course.semester])
    ws2.append(["评价份数", len(responses)])
    ws2.append([])
    ws2.append(["维度", "平均分"])
    ws2["A5"].font = Font(bold=True)
    ws2["B5"].font = Font(bold=True)
    total = len(responses)
    for key in DIMENSIONS:
        avg = round(sum(getattr(r, key) for r in responses) / total, 2) if total else 0
        ws2.append([DIM_LABELS[key], avg])

    # 情感分布
    ws2.append([])
    ws2.append(["情感分布", "人数"])
    ws2[f"A{ws2.max_row}"].font = Font(bold=True)
    ws2[f"B{ws2.max_row}"].font = Font(bold=True)
    sent_counts = {"positive": 0, "neutral": 0, "negative": 0, None: 0}
    for r in responses:
        sent_counts[r.sentiment if r.sentiment in sentiment_cn else None] += 1
    ws2.append(["正面", sent_counts["positive"]])
    ws2.append(["中性", sent_counts["neutral"]])
    ws2.append(["负面", sent_counts["negative"]])
    ws2.append(["未分析", sent_counts[None]])

    # ---------- 输出为内存文件 ----------
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    filename = f"course_{course_id}_report.xlsx"
    return send_file(
        buffer,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=filename,
    )
