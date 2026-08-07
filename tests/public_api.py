"""Shared parsing helpers for the nsx-physiokit release tests.

Kept dependency-free on purpose: these run on a bare `python3` in CI without
NSX, CMake, or an Arm toolchain.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INCLUDES = ROOT / "includes-api"
SRC = ROOT / "src"

_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_LINE_COMMENT = re.compile(r"//[^\n]*")

#: Entry points that are declared but intentionally not implemented in v0.1.0.
#: Each must return 1 and must not write through its output pointer.
NON_FUNCTIONAL_API = {
    "pk_resample_signal_f32": SRC / "pk_filter.c",
    "pk_resample_categorical_u32": SRC / "pk_filter.c",
    "pk_ecg_derive_respiratory_rate": SRC / "pk_ecg.c",
    "pk_hrv_compute_freq_metrics_from_rr_intervals": SRC / "pk_hrv.c",
}


def strip_comments(text: str) -> str:
    return _LINE_COMMENT.sub("", _BLOCK_COMMENT.sub("", text))


def declared_functions() -> set[str]:
    """Function names declared by any public header."""
    names: set[str] = set()
    for header in sorted(INCLUDES.glob("*.h")):
        body = strip_comments(header.read_text(encoding="utf-8"))
        for match in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", body):
            names.add(match.group(1))
    return names


def defined_functions() -> dict[str, str]:
    """Map of externally linked function name -> defining source file name.

    Uses a brace-depth scan rather than a regex so both definition styles used
    in this module are handled: return type on its own line, and return type on
    the same line as the name. Only depth-0 definitions whose header ends in a
    parameter list are considered, and headers containing ``static`` are
    excluded because those symbols have internal linkage.

    ``tests/compile_symbol_smoke.sh`` cross-checks this against real ``nm``
    output, so a parsing regression cannot silently weaken the symbol contract.
    """
    found: dict[str, str] = {}
    for source in sorted(SRC.glob("*.c")):
        text = _strip_literals(strip_comments(source.read_text(encoding="utf-8")))
        depth = 0
        segment_start = 0
        for index, char in enumerate(text):
            if char == "{":
                if depth == 0:
                    header = _strip_directives(text[segment_start:index])
                    name = _definition_name(header)
                    if name is not None and not re.search(r"\bstatic\b", header):
                        found[name] = source.name
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    segment_start = index + 1
            elif char == ";" and depth == 0:
                segment_start = index + 1
    return found


def _strip_directives(text: str) -> str:
    """Remove preprocessor lines so they cannot be mistaken for declarations."""
    return re.sub(r"(?m)^\s*#.*$", "", text).strip()


def _strip_literals(text: str) -> str:
    """Blank out string and character literals.

    The definition scanner counts braces, parentheses, and semicolons. A single
    brace inside a literal would desynchronize it and silently hide every later
    definition in the file, which would turn the symbol contract into a false
    pass. Replacing literal contents with spaces preserves offsets.
    """
    out = []
    index = 0
    length = len(text)
    while index < length:
        char = text[index]
        if char in "\"'":
            quote = char
            out.append(" ")
            index += 1
            while index < length:
                if text[index] == "\\" and index + 1 < length:
                    out.append("  ")
                    index += 2
                    continue
                if text[index] == quote:
                    out.append(" ")
                    index += 1
                    break
                out.append("\n" if text[index] == "\n" else " ")
                index += 1
            continue
        out.append(char)
        index += 1
    return "".join(out)


def _definition_name(header: str) -> str | None:
    """Extract the function name from a candidate definition header."""
    header = header.strip()
    if not header.endswith(")"):
        return None
    depth = 0
    for index in range(len(header) - 1, -1, -1):
        if header[index] == ")":
            depth += 1
        elif header[index] == "(":
            depth -= 1
            if depth == 0:
                match = re.search(r"([A-Za-z_]\w*)\s*$", header[:index])
                return match.group(1) if match else None
    return None


def function_body(source: Path, name: str) -> str:
    """Return the brace-balanced body of ``name`` defined in ``source``."""
    text = source.read_text(encoding="utf-8")
    match = re.search(rf"(?m)^{re.escape(name)}\s*\([^;]*?\)\s*\{{", text)
    if match is None:
        raise AssertionError(f"{name} is not defined in {source.name}")
    depth = 0
    start = text.index("{", match.start())
    for index in range(start, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1 : index]
    raise AssertionError(f"unbalanced braces in {source.name} for {name}")


def release_version() -> str:
    return (ROOT / "version.txt").read_text(encoding="utf-8").strip()


def metadata_version() -> str:
    text = (ROOT / "nsx-module.yaml").read_text(encoding="utf-8")
    match = re.search(r'(?m)^  version:\s*"([^"]+)"\s*$', text)
    if match is None:
        raise AssertionError("missing module version in nsx-module.yaml")
    return match.group(1)
