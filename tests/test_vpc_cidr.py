"""VPC CIDR 计算逻辑测试"""
from src.modules.vpc import _apply_cidr_offset


def test_cidr_offset_basic():
    """10.0.0.0/18 划分为 3 AZ × 3 类型 = 9 个子网，每个 /20"""
    cidr = _apply_cidr_offset("10.0.0.0/18", 0, 0, 3)
    assert cidr == "10.0.0.0/20"

    cidr = _apply_cidr_offset("10.0.0.0/18", 0, 1, 3)
    assert cidr == "10.0.16.0/20"

    cidr = _apply_cidr_offset("10.0.0.0/18", 1, 0, 3)
    assert cidr == "10.0.48.0/20"

    cidr = _apply_cidr_offset("10.0.0.0/18", 1, 1, 3)
    assert cidr == "10.0.64.0/20"

    cidr = _apply_cidr_offset("10.0.0.0/18", 2, 0, 3)
    assert cidr == "10.0.96.0/20"


def test_cidr_offset_2az():
    """2 AZ 的情形"""
    cidr = _apply_cidr_offset("10.0.0.0/20", 0, 0, 2)
    assert cidr == "10.0.0.0/22"

    cidr = _apply_cidr_offset("10.0.0.0/20", 1, 0, 2)
    assert cidr == "10.0.12.0/22"


def test_cidr_offset_type_index():
    """同一 AZ 内不同类型偏移"""
    cidr0 = _apply_cidr_offset("10.0.0.0/18", 0, 0, 3)
    cidr1 = _apply_cidr_offset("10.0.0.0/18", 0, 1, 3)
    cidr2 = _apply_cidr_offset("10.0.0.0/18", 0, 2, 3)
    assert cidr0 != cidr1
    assert cidr1 != cidr2
    assert cidr0 != cidr2
