"""Security helpers for GODMODE."""
import ast
import math
import operator
import os
import re
import shlex


# Allowed characters for package/service/file names.
# (\Z instead of $: Python's $ also matches before a trailing newline.)
_SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_.@:/+-]+\Z")
_SAFE_PATH_RE = re.compile(r"^[A-Za-z0-9_./~@:-]+\Z")
_SAFE_HOST_RE = re.compile(r"^[A-Za-z0-9_.:-]+\Z")


def is_safe_name(name):
    """Return True if name looks like a safe command argument."""
    return bool(name and _SAFE_NAME_RE.match(name))


def is_safe_path(path):
    """Return True if path contains only safe characters."""
    return bool(path and _SAFE_PATH_RE.match(path))


def is_safe_host(host):
    """Return True if host contains only safe characters."""
    return bool(host and _SAFE_HOST_RE.match(host))


def sanitize_package_name(name):
    """Validate a package name. Returns cleaned name or None."""
    if not isinstance(name, str):
        return None
    name = name.strip()
    if not name or name.startswith("-"):
        return None
    if not is_safe_name(name):
        return None
    return name


def sanitize_service_name(name):
    """Validate a systemd service name. Returns cleaned name or None."""
    if not isinstance(name, str):
        return None
    name = name.strip()
    if not name or name.startswith("-"):
        return None
    if not is_safe_name(name):
        return None
    return name


def sanitize_path(path):
    """Validate and expand a user-provided path. Returns absolute path or None."""
    if not isinstance(path, str):
        return None
    path = path.strip()
    if not path:
        return None
    if not is_safe_path(path):
        return None
    path = os.path.expanduser(path)
    return os.path.abspath(path)


def sanitize_host(host):
    """Validate a host/IP string. Returns host or None."""
    if not isinstance(host, str):
        return None
    host = host.strip()
    if not host or host.startswith("-"):
        # Leading '-' would be parsed as an option by ping/nslookup.
        return None
    if not is_safe_host(host):
        return None
    return host


def split_editor(editor_string):
    """Split an editor command string safely using shlex."""
    if not editor_string:
        return None
    try:
        return shlex.split(editor_string)
    except ValueError:
        return None


# Safe calculator operators.
_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}


def safe_eval(expr):
    """Evaluate a simple mathematical expression safely.

    Supports numbers, +, -, *, /, //, %, **, parentheses and math constants.
    Returns the numeric result or raises ValueError.
    """
    if not isinstance(expr, str):
        raise ValueError("Expression must be a string")
    if len(expr) > 200:
        raise ValueError("Expression is too long (maximum 200 characters)")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"Invalid expression: {e}") from e

    if sum(1 for _ in ast.walk(tree)) > 100:
        raise ValueError("Expression is too complex")

    def _eval(node):
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError("Only numeric constants allowed")
        if isinstance(node, ast.BinOp):
            op_type = type(node.op)
            if op_type not in _OPERATORS:
                raise ValueError(f"Unsupported operator: {op_type.__name__}")
            left, right = _eval(node.left), _eval(node.right)
            if op_type is ast.Pow and (abs(right) > 100 or abs(left) > 1e100):
                raise ValueError("Exponentiation is limited to avoid excessive computation")
            result = _OPERATORS[op_type](left, right)
            if isinstance(result, (int, float)) and abs(result) > 1e100:
                raise ValueError("Result is too large")
            return result
        if isinstance(node, ast.UnaryOp):
            op_type = type(node.op)
            if op_type not in _OPERATORS:
                raise ValueError(f"Unsupported unary operator: {op_type.__name__}")
            result = _OPERATORS[op_type](_eval(node.operand))
            if isinstance(result, (int, float)) and abs(result) > 1e100:
                raise ValueError("Result is too large")
            return result
        if isinstance(node, ast.Call):
            raise ValueError("Function calls are not allowed")
        if isinstance(node, ast.Name):
            if node.id == "pi":
                return math.pi
            if node.id == "e":
                return math.e
            raise ValueError(f"Unknown name: {node.id}")
        raise ValueError(f"Unsupported syntax: {type(node).__name__}")

    return _eval(tree)
