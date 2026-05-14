"""工具函数单元测试"""
from src.utils.helpers import to_pascal_case, generate_password, is_production
from src.utils.naming import create_resource_name, prefix_with_project
from src.types import TagsConfig


def test_to_pascal_case():
    assert to_pascal_case("hello-world") == "HelloWorld"
    assert to_pascal_case("foo_bar") == "FooBar"
    assert to_pascal_case("already") == "Already"


def test_generate_password_length():
    pw = generate_password(32)
    assert len(pw) == 32


def test_generate_password_default():
    pw = generate_password()
    assert len(pw) == 32


def test_generate_password_chars():
    pw = generate_password(64)
    assert len(pw) == 64
    assert any(c.isupper() for c in pw)
    assert any(c.islower() for c in pw)
    assert any(c.isdigit() for c in pw)


def test_is_production():
    assert is_production("prod") is True
    assert is_production("dev") is False
    assert is_production("staging") is False


def test_create_resource_name():
    tags = TagsConfig(environment="dev", project="myapp", owner="team")
    name = create_resource_name(tags, "vpc", "main")
    assert name == "myapp-dev-vpc-main"


def test_prefix_with_project():
    tags = TagsConfig(environment="staging", project="acme", owner="ops")
    name = prefix_with_project(tags, "cluster")
    assert name == "acme-staging-cluster"
