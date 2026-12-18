"""Build Kaggle notebooks from readable Python sources in notebooks/src/.

Cells are separated by "# %%" lines; "# %% [markdown]" starts a markdown cell
(each line prefixed with "# "). The line "# %% embed aasaan" becomes one
%%writefile cell per module of the aasaan package, so a notebook runs on Kaggle
with no access to this repository.

    python notebooks/build.py            # builds every notebook
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "notebooks" / "src"
PACKAGE = ROOT / "aasaan"



def _cell(kind: str, lines: list[str]) -> dict:
    while lines and not lines[-1].strip():
        lines.pop()
    source = [line + "\n" for line in lines]
    if source:
        source[-1] = source[-1].rstrip("\n")
    cell = {"cell_type": kind, "metadata": {}, "source": source}
    if kind == "code":
        cell.update(execution_count=None, outputs=[])
    return cell


def _embed_cells() -> list[dict]:
    cells = [_cell("code", ["!mkdir -p aasaan"])]
    for module in sorted(PACKAGE.glob("*.py")):  # the whole package, so nothing can be left out
        text = module.read_text(encoding="utf-8")
        cells.append(_cell("code", [f"%%writefile aasaan/{module.name}", *text.splitlines()]))
    return cells


# Ready-to-run variants: the same notebook with one setting changed.
VARIANTS = {"02_generate": ("02_generate_trial", "TRIAL_REQUESTS = 0 ", "TRIAL_REQUESTS = 5 ")}


def build(source: Path, name: str = "", change: tuple[str, str] | None = None) -> Path:
    cells, kind, lines = [], None, []
    text = source.read_text(encoding="utf-8")
    if change:
        assert text.count(change[0]) == 1, f"{change[0]!r} is not in {source.name} exactly once"
        text = text.replace(*change)
    for line in text.splitlines():
        if line.startswith("# %%"):
            if kind:
                cells.append(_cell(kind, lines))
            if line.strip() == "# %% embed aasaan":
                cells.extend(_embed_cells())
                kind, lines = None, []
            else:
                kind, lines = ("markdown" if "[markdown]" in line else "code"), []
            continue
        if kind == "markdown":
            line = line[2:] if line.startswith("# ") else line.lstrip("#")
        if kind:
            lines.append(line)
    if kind:
        cells.append(_cell(kind, lines))

    notebook = {
        "cells": cells,
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                     "language_info": {"name": "python"}},
        "nbformat": 4, "nbformat_minor": 5,
    }
    target = ROOT / "notebooks" / f"{name or source.stem}.ipynb"
    target.write_text(json.dumps(notebook, indent=1, ensure_ascii=False), encoding="utf-8")
    return target


if __name__ == "__main__":
    names = sys.argv[1:] or [p.stem for p in sorted(SRC.glob("*.py"))]
    for name in names:
        print("built", build(SRC / f"{name}.py").relative_to(ROOT))
        if name in VARIANTS:
            variant, old, new = VARIANTS[name]
            print("built", build(SRC / f"{name}.py", variant, (old, new)).relative_to(ROOT))
