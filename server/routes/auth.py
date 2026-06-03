"""
鉴权接口
POST /api/auth/login → 返回 JWT token
"""
from flask import Blueprint, request, jsonify
from werkzeug.security import check_password_hash
from flask_jwt_extended import create_access_token

from models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/login", methods=["POST"])
def login():
    """
    请求体：{ "username": "...", "password": "..." }
    成功：  { "code": 0, "token": "...", "user": {...} }
    失败：  401
    """
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"code": 400, "msg": "用户名和密码不能为空"}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({"code": 401, "msg": "用户名或密码错误"}), 401

    # identity 必须为字符串；角色写入 claims 供权限校验
    token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role},
    )
    return jsonify({"code": 0, "token": token, "user": user.to_dict()})
