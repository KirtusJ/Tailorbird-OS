"""Read complete functions for the offline Humboldt tests."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]


def select(path, functions, constants=""):
    """These sources use top-level fn declarations with unindented ends."""
    text = (ROOT / (path + ".txt")).read_text(encoding="utf8")
    chunks = []
    for name in constants.split():
        match = re.findall(rf"^const {name} = .*", text, re.M)
        if len(match) != 1:
            raise ValueError(f"{path} expected one constant {name}")
        chunks.extend(match)
    for name in functions.split():
        match = re.findall(rf"^fn {name}\([^\n]*?(?:\}}[^\n]*$|\n.*?^\}}[^\n]*$)", text, re.M | re.S)
        if len(match) != 1:
            raise ValueError(f"{path} expected one function {name}")
        chunks.extend(match)
    return "\n".join(chunks) + "\n"
