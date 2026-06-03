"""
数据库初始化 + 演示数据

运行：python seed.py

演示账号（密码均为 123456）：
    管理员: admin
    教师:   teacher1 / teacher2
    学生:   student1 / student2 / student3
"""
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash

from app import create_app
from extensions import db
from models import User, Course, Enrollment, Questionnaire, Response
from utils.security import hash_student

app = create_app()


def seed():
    with app.app_context():
        db.drop_all()
        db.create_all()

        pwd = generate_password_hash("123456")

        # ---------- 用户 ----------
        admin = User(username="admin", password_hash=pwd, role="admin", name="系统管理员")
        t1 = User(username="teacher1", password_hash=pwd, role="teacher", name="张老师")
        t2 = User(username="teacher2", password_hash=pwd, role="teacher", name="李老师")
        s1 = User(username="student1", password_hash=pwd, role="student", name="王同学")
        s2 = User(username="student2", password_hash=pwd, role="student", name="陈同学")
        s3 = User(username="student3", password_hash=pwd, role="student", name="刘同学")
        db.session.add_all([admin, t1, t2, s1, s2, s3])
        db.session.commit()

        # ---------- 课程（含同名课程的历史学期，便于趋势图） ----------
        ds_2023s = Course(name="数据结构", teacher_id=t1.id, semester="2023春")
        ds_2023a = Course(name="数据结构", teacher_id=t1.id, semester="2023秋")
        ds_2024s = Course(name="数据结构", teacher_id=t1.id, semester="2024春")
        os_2024s = Course(name="操作系统", teacher_id=t1.id, semester="2024春")
        math = Course(name="高等数学", teacher_id=t2.id, semester="2024春")
        db.session.add_all([ds_2023s, ds_2023a, ds_2024s, os_2024s, math])
        db.session.commit()

        # ---------- 选课（当前学期 2024春） ----------
        db.session.add_all([
            Enrollment(student_id=s1.id, course_id=ds_2024s.id),
            Enrollment(student_id=s1.id, course_id=os_2024s.id),
            Enrollment(student_id=s1.id, course_id=math.id),
            Enrollment(student_id=s2.id, course_id=ds_2024s.id),
            Enrollment(student_id=s3.id, course_id=ds_2024s.id),
        ])

        # ---------- 问卷（当前开放，针对当前学期课程） ----------
        now = datetime.utcnow()
        q_ds = Questionnaire(course_id=ds_2024s.id, open_time=now - timedelta(days=1),
                             close_time=now + timedelta(days=30), is_active=True)
        q_os = Questionnaire(course_id=os_2024s.id, open_time=now - timedelta(days=1),
                             close_time=now + timedelta(days=30), is_active=True)
        q_math = Questionnaire(course_id=math.id, open_time=now - timedelta(days=1),
                               close_time=now + timedelta(days=30), is_active=True)
        # 历史问卷（已关闭，用于趋势数据）
        q_ds23s = Questionnaire(course_id=ds_2023s.id, open_time=now - timedelta(days=400),
                                close_time=now - timedelta(days=380), is_active=False)
        q_ds23a = Questionnaire(course_id=ds_2023a.id, open_time=now - timedelta(days=200),
                                close_time=now - timedelta(days=180), is_active=False)
        db.session.add_all([q_ds, q_os, q_math, q_ds23s, q_ds23a])
        db.session.commit()

        # ---------- 演示评价（匿名） ----------
        def add_response(q, stu, scores, comment, sentiment=None):
            db.session.add(Response(
                questionnaire_id=q.id,
                student_hash=hash_student(stu.username),
                teaching_method=scores[0], course_content=scores[1], homework=scores[2],
                interaction=scores[3], overall=scores[4], comment=comment,
                sentiment=sentiment,
            ))

        # 当前学期数据结构课的评价（预置情感，便于无 Ollama 时看板也有数据）
        add_response(q_ds, s2, [5, 4, 4, 5, 5], "老师讲解清晰，课堂互动多，收获很大", "positive")
        add_response(q_ds, s3, [3, 4, 2, 3, 4], "作业有点多，整体内容充实但考试偏难", "neutral")
        # 历史趋势数据
        add_response(q_ds23s, s2, [3, 4, 3, 4, 3], "内容还可以", "neutral")
        add_response(q_ds23a, s3, [4, 4, 4, 4, 4], "讲得不错", "positive")
        db.session.commit()

        print("[OK] 数据库初始化完成！演示账号密码均为 123456")
        print("     管理员: admin | 教师: teacher1/teacher2 | 学生: student1/student2/student3")


if __name__ == "__main__":
    seed()
