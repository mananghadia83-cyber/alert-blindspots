import ast
import tokenize

import pytest

from alert_blindspots.pinned_filter import PINNED_COMMIT, PROJECT_ROOT, git_in_checkout, verify_checkout

PYTHON_FILES = sorted(
    path for folder in ("src", "tests", "scripts") for path in (PROJECT_ROOT / folder).rglob("*.py")
)


def test_fink_checkout_is_pinned_and_unmodified():
    verify_checkout()
    assert git_in_checkout("rev-parse", "HEAD") == PINNED_COMMIT


@pytest.mark.parametrize("path", PYTHON_FILES, ids=lambda path: path.name)
def test_code_has_no_comments_or_docstrings(path):
    with path.open("rb") as handle:
        tokens = list(tokenize.tokenize(handle.readline))
    assert not [token for token in tokens if token.type == tokenize.COMMENT]
    documented = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    nodes = [node for node in ast.walk(ast.parse(path.read_text())) if isinstance(node, documented)]
    assert not [node for node in nodes if ast.get_docstring(node)]
