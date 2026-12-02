"""Save lessons written by hand (or by a Claude Code session) without an API key.

Put the lessons in a folder, one sub-folder per lesson number, each holding
one JSON file per level and language in the shape generate.py describes
(see LESSON_SCHEMA and prompt_for in generate.py):

    batch/
      2/beginner-English.json
      2/beginner-Hindi.json
      2/advanced-English.json
      2/advanced-Hindi.json
      3/...

Then run:

    python scripts/save_lessons.py batch

Every file is checked first; if any has a problem, nothing is saved. Then
each lesson is saved to lessons/NNN/ and lessons/index.json and the
glossaries are rebuilt. Existing lessons are not overwritten.
"""

import json
import re
import sys
import types
from pathlib import Path

# generate.py imports anthropic; it is not needed here.
if "anthropic" not in sys.modules:
    fake = types.ModuleType("anthropic")
    fake.Anthropic = object
    sys.modules["anthropic"] = fake

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate  # noqa: E402

SECTIONS = ["why", "points", "floor", "numbers", "mistakes", "tip", "quiz", "terms", "today"]


def check(lesson: dict) -> list[str]:
    problems = [f"missing field: {k}" for k in generate.LESSON_SCHEMA["required"] if k not in lesson]
    if problems:
        return problems
    if len(lesson["key_points"]) < 3:
        problems.append("fewer than 3 key points")
    if not lesson["quiz"]:
        problems.append("no quiz questions")
    for q in lesson["quiz"]:
        if len(q["options"]) < 2 or not (0 <= q["answer"] < len(q["options"])):
            problems.append(f"quiz answer out of range: {q['q']}")
    problems += [f"missing label: {k}" for k in SECTIONS if k not in lesson["labels"]]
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
    nums = sorted(int(d.name) for d in src.iterdir() if d.is_dir() and d.name.isdigit())
    if not nums:
        print(f"no lesson folders in {src}")
        return 1
    bad, todo = False, []
    for n in nums:
        if not 1 <= n <= len(generate.CURRICULUM):
            print(f"{n}: no such lesson (course has {len(generate.CURRICULUM)})")
            bad = True
            continue
        for level in generate.LEVELS:
            for lang in generate.LANGS:
                f = src / str(n) / f"{level}-{lang}.json"
                if not f.exists():
                    print(f"missing file: {f}")
                    bad = True
                    continue
                try:
                    lesson = json.loads(f.read_text(encoding="utf-8"))
                except json.JSONDecodeError as e:
                    print(f"{f}: not valid JSON: {e}")
                    bad = True
                    continue
                for p in check(lesson):
                    print(f"{f}: {p}")
                    bad = True
                todo.append((n, level, lang, lesson))
    if bad:
        print("nothing saved")
        return 1
    made = skipped = 0
    for n, level, lang, lesson in todo:
        if (generate.lesson_dir(n) / f"{level}-{lang}.json").exists():
            skipped += 1
            continue
        generate.save_lesson(n, level, lang, lesson)
        made += 1
    generate.rebuild_index()
    print(f"lessons {nums[0]}-{nums[-1]}: made {made}, already there {skipped}, failed 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
