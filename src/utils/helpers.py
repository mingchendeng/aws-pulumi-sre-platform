import secrets
import string


def to_pascal_case(text: str) -> str:
    return "".join(word.capitalize() for word in text.replace("-", "_").split("_"))


def generate_password(length: int = 32) -> str:
    chars = string.ascii_letters + string.digits + "!@#$%^&*()-_=+"
    return "".join(secrets.choice(chars) for _ in range(length))


def is_production(stack_name: str) -> bool:
    return stack_name == "prod"
