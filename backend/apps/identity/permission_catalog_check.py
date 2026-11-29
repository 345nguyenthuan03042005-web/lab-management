"""Offline AST/text checker for permission code catalog consistency."""
import ast
import os
import re
from pathlib import Path

from .permission_catalog import PERMISSION_CATALOG, find_catalog_issues

CODE_PATTERN = re.compile(r"\b(?:borrowings|equipment|maintenance|labs|lab_bookings|dashboard|profile|identity)\.[a-z][a-z0-9_.]*\b")
EXCLUDED_DIRS = {".git", "node_modules", "venv", "Scripts", "site-packages", "migration_review_stage4a"}


def discover_referenced_codes(root):
    """Collect codes from permission declarations/calls, parsing Python files as AST."""
    references = set()
    roots = root if isinstance(root, (tuple, list, set)) else (root,)
    for source_root in roots:
        for current, directories, filenames in os.walk(source_root):
            directories[:] = [name for name in directories if name not in EXCLUDED_DIRS and not name.startswith(".venv")]
            for filename in filenames:
                path = Path(current, filename)
                if path.suffix not in {".py", ".ts", ".tsx", ".js", ".jsx"}:
                    continue
                try:
                    content = path.read_text(encoding="utf-8")
                    if path.suffix == ".py":
                        tree = ast.parse(content, filename=str(path))
                        for node in ast.walk(tree):
                            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                                names = {target.id if isinstance(target, ast.Name) else target.attr
                                         for target in targets if isinstance(target, (ast.Name, ast.Attribute))}
                                if names.intersection({"permission_codes", "permission_map", "permission_by_action"}):
                                    references.update(CODE_PATTERN.findall(ast.get_source_segment(content, node.value) or ""))
                            if isinstance(node, ast.Call):
                                name = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
                                if name == "has_lab_permission" and len(node.args) > 1:
                                    references.update(CODE_PATTERN.findall(ast.get_source_segment(content, node.args[1]) or ""))
                    else:
                        for match in re.finditer(r"\.includes\(\s*(['\"])([^'\"]+)\1\s*\)", content):
                            references.update(CODE_PATTERN.findall(match.group(2)))
                        for match in re.finditer(r"permission\s*:\s*\[([^\]]*)\]", content):
                            references.update(CODE_PATTERN.findall(match.group(1)))
                except (OSError, UnicodeError, SyntaxError):
                    continue
    return references


def check_permission_catalog(root):
    return find_catalog_issues(PERMISSION_CATALOG, discover_referenced_codes(root))
