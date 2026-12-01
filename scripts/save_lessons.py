"""Save lessons written by hand (or by a Claude Code session) without an API key.

Put one JSON file per level and language in a folder, named like
"beginner-English.json", in the same shape generate.py asks Claude for
(see LESSON_SCHEMA and prompt_for in generate.py). Then run:

    SABAQ_DATE=2026-12-02 python scripts/save_lessons.py path/to/folder

It checks each file, then saves it through generate.py's own code, so
lessons/index.json and glossary/<language>.json are updated exactly as
the daily workflow would update them. Existing lessons are not overwritten.
"""

import json
import re
import sys
import types
from pathlib import Path

# generate.py imports anthropic; it is not needed here.
if "anthropic" not in sys.modules:
    fake = types.ModuleType("anthropic")

    class _Unused(Exception):
        pass

    fake.Anthropic = lambda *a, **k: None
    fake.RateLimitError = fake.APIStatusError = fake.APIConnectionError = _Unused
    sys.modules["anthropic"] = fake

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate  # noqa: E402


def check(path: Path, lesson: dict) -> list[str]:
    problems = [f"missing field: {k}" for k in generate.LESSON_SCHEMA["required"] if k not in lesson]
    if problems:
        return problems
    for q in lesson["quiz"]:
        if not (0 <= q["answer"] < len(q["options"])):
            problems.append(f"quiz answer out of range: {q['q']}")
    text = json.dumps({k: v for k, v in lesson.items() if k != "glossary"}, ensure_ascii=False).lower()
    for g in lesson["glossary"]:
        if not re.search(r"(?<!\w)" + re.escape(g["term"].strip().lower()) + r"(?!\w)", text):
            problems.append(f"glossary term not found in the card text: {g['term']}")
    return problems


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    src = Path(sys.argv[1])
    bad = False
    for level in generate.LEVELS:
        for lang in generate.LANGS:
            f = src / f"{level}-{lang}.json"
            if not f.exists():
                print(f"missing file: {f}")
                bad = True
                continue
            for p in check(f, json.loads(f.read_text(encoding="utf-8"))):
                print(f"{f.name}: {p}")
                bad = True
    if bad:
        return 1
    generate.write_lesson = lambda client, t, level, lang: json.loads(
        (src / f"{level}-{lang}.json").read_text(encoding="utf-8"))
    return generate.main()


if __name__ == "__main__":
    sys.exit(main())
