"""
鉴权工具：角色权限装饰器

JWT 中携带 identity=str(user_id) 与 additional_claims={"role": role}。
role_required 用于限制接口只能被特定角色访问（如学生不能访问教师接口）。
"""
from functools import wraps

from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt


def role_required(*roles):
    """
    用法：
        @role_required("teacher")
        @role_required("admin", "teacher")
    缺少有效 JWT -> 401；角色不匹配 -> 403。
    """
    def wrapper(fn):
        @wraps(fn)
        def decorator(*args, **kwargs):
            verify_jwt_in_request()  # 无/无效 token 时由 JWT 错误处理器返回 401
            claims = get_jwt()
            if claims.get("role") not in roles:
                return jsonify({"code": 403, "msg": "无权访问该资源（角色权限不足）"}), 403
            return fn(*args, **kwargs)
        return decorator
    return wrapper
