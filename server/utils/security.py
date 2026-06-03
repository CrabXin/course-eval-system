"""
安全相关工具：学号哈希
"""
import hashlib

from config import Config


def hash_student(username: str) -> str:
    """
    对学号做加盐 SHA-256 哈希。
    - 同一学号始终得到相同结果（用于防重复提交、查询自己的记录）
    - 不可逆，无法反推真实学号，保证匿名
    """
    raw = f"{Config.HASH_SALT}::{username}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
