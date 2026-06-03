"""
Flask 应用入口（应用工厂）

运行：
    python seed.py   # 首次：初始化数据库 + 演示数据
    python app.py    # 启动服务（默认 http://localhost:5000）
"""
import os

from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from extensions import db, jwt


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 确保 SQLite 所在的 instance 目录存在
    os.makedirs(os.path.join(os.path.dirname(__file__), "instance"), exist_ok=True)

    # 初始化扩展
    db.init_app(app)
    jwt.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": "*"}})  # 允许前端跨域

    # 注册蓝图
    from routes.auth import auth_bp
    from routes.student import student_bp
    from routes.teacher import teacher_bp
    from routes.admin import admin_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(teacher_bp)
    app.register_blueprint(admin_bp)

    _register_error_handlers(app)
    _register_jwt_handlers(app)

    @app.route("/api/health")
    def health():
        return jsonify({"code": 0, "status": "ok"})

    return app


def _register_error_handlers(app):
    """统一的 HTTP 错误响应（始终返回 JSON）"""

    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"code": 400, "msg": "请求参数错误"}), 400

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"code": 404, "msg": "资源不存在"}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"code": 405, "msg": "请求方法不被允许"}), 405

    @app.errorhandler(500)
    def server_error(e):
        # 生产环境应记录日志，这里返回友好提示
        return jsonify({"code": 500, "msg": "服务器内部错误"}), 500

    @app.errorhandler(Exception)
    def unhandled(e):
        # 兜底，避免栈信息直接暴露给前端
        app.logger.exception(e)
        return jsonify({"code": 500, "msg": f"服务异常：{type(e).__name__}"}), 500


def _register_jwt_handlers(app):
    """JWT 相关错误统一返回 JSON（而非默认的 422/401 文本）"""

    @jwt.expired_token_loader
    def expired(_h, _p):
        return jsonify({"code": 401, "msg": "登录已过期，请重新登录"}), 401

    @jwt.invalid_token_loader
    def invalid(_reason):
        return jsonify({"code": 401, "msg": "无效的身份凭证"}), 401

    @jwt.unauthorized_loader
    def missing(_reason):
        return jsonify({"code": 401, "msg": "缺少身份凭证，请先登录"}), 401


app = create_app()


if __name__ == "__main__":
    # debug=True 开启热重载：改动后端代码后自动重启，无需手动 Ctrl+C
    # （依赖 watchdog>=3，已在 requirements.txt 中声明）
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=True)
