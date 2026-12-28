"""Independent deterministic artifact checks. Candidate source is never executed."""
import ast
from pathlib import PurePosixPath

from .providers import GOLDEN


def inspect_code(files):
    findings = []
    if not isinstance(files, dict) or not files or len(files) > 20:
        return ["Missing or invalid source proposal"]
    for name, code in files.items():
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or path.suffix != ".py" or "\\" in name:
            findings.append("Invalid candidate file path")
            continue
        if not isinstance(code, str) or len(code) > 40_000:
            findings.append(f"{name}: invalid source")
            continue
        try:
            tree = ast.parse(code)
        except SyntaxError:
            findings.append(f"{name}: syntax error")
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                called = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
                if called in {"eval", "exec", "compile", "__import__", "system", "popen"}:
                    findings.append(f"{name}:{node.lineno}: disallowed dynamic execution")
                if any(k.arg == "shell" and isinstance(k.value, ast.Constant) and k.value.value is True
                       for k in node.keywords):
                    findings.append(f"{name}:{node.lineno}: shell=True")
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [n.name for n in node.names] if isinstance(node, ast.Import) else [node.module or ""]
                if any(n.split(".")[0] in {"subprocess", "pickle", "ctypes"} for n in names):
                    findings.append(f"{name}:{node.lineno}: risky import")
    return sorted(set(findings))


def evaluate(artifacts):
    req = artifacts.get("requirements", {})
    arch = artifacts.get("architecture", {})
    tests = artifacts.get("testing", {})
    actual = {
        "stories": {v.get("id") for v in req.get("stories", []) if isinstance(v, dict)},
        "routes": set(arch.get("routes", [])),
        "controls": set(arch.get("controls", [])),
        "test_cases": set(tests.get("cases", [])),
    }
    checks = [{"category": category, "expected": item, "passed": item in actual[category]}
              for category in actual for item in GOLDEN[category]]
    passed = sum(check["passed"] for check in checks)
    return {"checks": checks, "passed": passed, "total": len(checks),
            "score": passed / len(checks), "gate_passed": passed == len(checks),
            "scope": "Golden artifact coverage, not semantic correctness or real test execution"}
