"""Write Sabaq lessons with the Claude API (optional; needs API credit).

The course is 90 numbered lessons (CURRICULUM below). Each lesson is saved
under lessons/NNN/<level>-<lang>.json, and lessons/index.json plus
glossary/<language>.json are rebuilt so the app can read them. The app
itself decides which lessons are open: one new lesson every day at
6:00 AM India time, plus any the reader opens early with "Read next".

Lessons can also be written without an API key: see save_lessons.py.

Settings (environment variables):
  ANTHROPIC_API_KEY  your Claude API key
  SABAQ_LEVELS       e.g. "beginner,advanced"
  SABAQ_LANGS        e.g. "English,Hindi"
  SABAQ_MODEL        Claude model id (default: claude-opus-5-5)
  SABAQ_LESSONS      which lessons to write, e.g. "5" or "5-12"
                     (default: the first lesson that is missing)
"""

import datetime as dt
import json
import os
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import anthropic

ROOT = Path(__file__).resolve().parent.parent
LESSONS = ROOT / "lessons"
GLOSSARY = ROOT / "glossary"
TZ = ZoneInfo("Asia/Kolkata")

MODEL = os.environ.get("SABAQ_MODEL", "claude-opus-5-5")
LEVELS = [x.strip() for x in os.environ.get("SABAQ_LEVELS", "beginner,advanced").split(",") if x.strip()]
LANGS = [x.strip() for x in os.environ.get("SABAQ_LANGS", "English,Hindi").split(",") if x.strip()]

CURRICULUM = [
    ("Industrial Communication", "Modbus RTU over RS-485: wiring, termination and addressing"),
    ("Electrical Fundamentals", "Voltage, current, resistance and power: Ohm's law in a control panel"),
    ("Electrical Fundamentals", "AC and DC supply, electrical frequency and phase sequence"),
    ("Electrical Fundamentals", "Single-phase vs three-phase systems, star and delta connections"),
    ("Electrical Fundamentals", "Active, reactive and apparent power, and power factor"),
    ("Electrical Fundamentals", "Earthing and grounding: PE, bonding and why it saves lives"),
    ("Electrical Fundamentals", "Short-circuit vs overload: how protection works"),
    ("Electrical Fundamentals", "Lockout/tagout (LOTO) and electrical safety"),
    ("Advanced Electronics", "Resistors, capacitors and inductors in real circuits"),
    ("Advanced Electronics", "Diodes, rectifiers, Zener diodes and flyback diodes"),
    ("Advanced Electronics", "Transistors and MOSFETs as switches: driving loads from logic"),
    ("Advanced Electronics", "Op-amps in signal conditioning: buffers, amplifiers and filters"),
    ("Advanced Electronics", "ADC and DAC: resolution, sampling rate and aliasing"),
    ("Advanced Electronics", "Microcontrollers vs PLCs: Arduino, ESP32 and STM32 in industry"),
    ("Advanced Electronics", "Board-level communication: UART, SPI, I2C and CAN"),
    ("Advanced Electronics", "Power electronics: IGBTs, H-bridges and PWM motor drivers"),
    ("Advanced Electronics", "Optocouplers, isolation and EMI/EMC in control panels"),
    ("Advanced Electronics", "Reading electronic schematics, datasheets and PCB basics"),
    ("Electrical Drawings", "Electrical symbols and how to read a drawing set"),
    ("Electrical Drawings", "Single line diagram (SLD), power circuit and control circuit diagrams"),
    ("Electrical Drawings", "Terminal diagrams, wire numbering, cable schedules, panel layout and BOM"),
    ("Electrical Drawings", "IEC 60204-1 essentials and the AutoCAD Electrical workflow"),
    ("Industrial Components", "MCB, MCCB, ACB and fuses: choosing circuit protection"),
    ("Industrial Components", "MPCB and thermal overload relays"),
    ("Industrial Components", "Contactors, intermediate relays and SSRs: choosing the right switch"),
    ("Industrial Components", "SMPS 24 V DC supplies, control transformers, terminal blocks and panel building"),
    ("Motor Control", "Three-phase induction motor: construction, synchronous speed, slip and nameplate"),
    ("Motor Control", "DOL and star-delta starters with auxiliary contacts"),
    ("Motor Control", "Forward and reverse control with interlocking, and motor braking"),
    ("Motor Control", "Motor protection and insulation testing with a megger"),
    ("Motor Control", "Servo motors vs stepper motors"),
    ("Motor Control", "BLDC and PMSM motors: field-oriented control basics"),
    ("Motor Control", "Gearboxes, belts, ball screws and conveyor motor selection"),
    ("Sensors & Instrumentation", "Inductive and capacitive proximity sensors and limit switches"),
    ("Sensors & Instrumentation", "Photoelectric, ultrasonic and magnetic sensors"),
    ("Sensors & Instrumentation", "PNP vs NPN sensors, sinking vs sourcing, NO vs NC outputs"),
    ("Sensors & Instrumentation", "Analog sensors: 4-20 mA transmitters, RTDs and thermocouples"),
    ("Sensors & Instrumentation", "Encoders (incremental, absolute, A/B/Z) and high-speed counters"),
    ("Sensors & Instrumentation", "Load cells, pressure, flow and level measurement"),
    ("Sensors & Instrumentation", "Sensor calibration and troubleshooting"),
    ("VFD", "How a VFD works: rectifier, DC bus, inverter, PWM, frequency and RPM"),
    ("VFD", "VFD terminals and parameter setup: acceleration, deceleration, forward and reverse"),
    ("VFD", "VFD speed references: digital multi-speed, 0-10 V and 4-20 mA"),
    ("VFD", "PLC-to-VFD interfacing, fault codes and motor protection"),
    ("VFD", "Dynamic braking, regenerative braking and multi-VFD synchronization"),
    ("VFD", "Mitsubishi FR-D700 programming step by step"),
    ("PLC", "PLC architecture: CPU, memory, I/O modules, relay vs transistor outputs"),
    ("PLC", "PLC scan cycle: input read, logic solve, output write"),
    ("PLC", "PLC addressing, Boolean logic and ladder basics: contacts, coils, SET/RESET"),
    ("PLC", "Timers and counters"),
    ("PLC", "Data movement, comparison, math instructions and analog scaling"),
    ("PLC", "Interlocking logic and sequence programming with state machines"),
    ("PLC", "Interrupt programming and high-speed counter programming"),
    ("PLC", "PLC diagnostics, online monitoring and simulation"),
    ("PLC", "Structured Text, Function Block Diagram and Sequential Function Chart"),
    ("PLC", "Function blocks and reusable PLC code structure"),
    ("Mitsubishi PLC", "Mitsubishi FX, FX5, Q and iQ-R with GX Works2/GX Works3 setup"),
    ("Mitsubishi PLC", "Mitsubishi devices X, Y, M, D, T, C and data conversion"),
    ("Mitsubishi PLC", "Mitsubishi analog and high-speed counter setup, HMI and VFD links"),
    ("Mitsubishi PLC", "Mitsubishi diagnostics, upload/download, backup and restore"),
    ("Industrial Communication", "RS232 vs RS485 serial, and Ethernet IP address and subnet mask"),
    ("Industrial Communication", "Modbus TCP, master/slave and client/server"),
    ("Industrial Communication", "Mitsubishi MC protocol, CC-Link and CC-Link IE Field Basic"),
    ("Industrial Communication", "PROFINET, PROFIBUS, EtherNet/IP and EtherCAT"),
    ("Industrial Communication", "OPC UA, MQTT and network troubleshooting with Wireshark"),
    ("HMI & SCADA", "HMI architecture, Mitsubishi GOT and GT Designer3 screens and tags"),
    ("HMI & SCADA", "HMI alarms, data logging, trends, recipes, user levels and backup"),
    ("HMI & SCADA", "SCADA architecture, historians and OEE"),
    ("Conveyor Automation", "Conveyor types, speed calculation, product detection, tracking and sync"),
    ("Conveyor Automation", "Conveyor zone control, accumulation, jam detection, interlocks and modes"),
    ("Control & Motion", "Open-loop vs closed-loop control, PID and PID tuning"),
    ("Control & Motion", "Servo positioning, homing, electronic gearing and camming"),
    ("Control & Motion", "Machine vision basics: lighting, lenses, inspection and barcode reading"),
    ("Robotics", "Industrial robot types: articulated, SCARA, delta, Cartesian and cobots"),
    ("Robotics", "Robot coordinate frames: world, base, tool (TCP) and user frames"),
    ("Robotics", "Robot kinematics: forward vs inverse kinematics"),
    ("Robotics", "Robot programming: teach pendant, motion types and offline simulation"),
    ("Robotics", "Robot end-effectors: vacuum, pneumatic and electric grippers"),
    ("Robotics", "Robot to PLC handshaking and robot cell integration"),
    ("Robotics", "Collaborative robots and robot safety: ISO 10218 and ISO/TS 15066"),
    ("Autonomous Systems", "AGVs vs AMRs: how mobile robots move material"),
    ("Autonomous Systems", "Robot perception: LiDAR, cameras, IMU and sensor fusion"),
    ("Autonomous Systems", "SLAM and localization: how a robot knows where it is"),
    ("Autonomous Systems", "Path planning and obstacle avoidance"),
    ("Autonomous Systems", "ROS 2 basics for autonomous robots"),
    ("Safety & Standards", "Emergency stop circuits, safety relays, guard interlocking and safety PLCs"),
    ("Safety & Standards", "Machine risk assessment, ISO 13849-1 PL and IEC 62061 SIL"),
    ("Commissioning", "Panel commissioning tests, FAT and SAT"),
    ("Commissioning", "Fault finding, alarm analysis, preventive and predictive maintenance"),
    ("Power Monitoring", "Power monitoring: CT/PT, kWh, Modbus power meters, harmonics and energy efficiency"),
]


def topic_for(n: int) -> dict:
    """Lesson n (1-based) of the course."""
    track, topic = CURRICULUM[n - 1]
    return {"n": n, "of": len(CURRICULUM), "track": track, "topic": topic}


def lesson_dir(n: int) -> Path:
    return LESSONS / f"{n:03d}"


def _obj(props: dict) -> dict:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


S = {"type": "string"}
SA = {"type": "array", "items": S}
LESSON_SCHEMA = _obj({
    "title": S,
    "summary": S,
    "why_it_matters": S,
    "key_points": SA,
    "field_example": _obj({"scenario": S, "steps": SA}),
    "numbers": _obj({"title": S, "working": SA, "result": S}),
    "mistakes": {"type": "array", "items": _obj({"mistake": S, "fix": S})},
    "pro_tip": S,
    "quiz": {"type": "array", "items": _obj({"q": S, "options": SA, "answer": {"type": "integer"}, "why": S})},
    "glossary": {"type": "array", "items": _obj({"term": S, "meaning": S})},
    "try_today": S,
    "labels": _obj({k: S for k in ["why", "points", "floor", "numbers", "mistakes", "tip", "quiz", "terms", "today"]}),
})


def prompt_for(t: dict, level: str, lang: str) -> str:
    if lang == "English":
        lang_rule = "Write in simple English."
    elif lang == "Hinglish":
        lang_rule = ("Write in Hinglish: Hindi in Roman (English) letters, mixed naturally with English, "
                     "the way Indian engineers talk. Keep technical terms in English.")
    else:
        lang_rule = (f"Write ALL text in {lang}, in its native script. Keep technical terms and abbreviations "
                     "(PLC, VFD, PNP, PID, mA, etc.) in English, as engineers in India actually say them.")
    who = ("Beginner: a student or new technician. Explain simply, with no unexplained jargon, but keep it practical."
           if level == "beginner" else
           "Advanced: a working automation or robotics engineer. Skip basics; give design decisions, standards, "
           "failure modes and real numbers.")
    return f"""You write the daily study card for "Sabaq", a learning app for industrial automation, electronics and robotics.
The card must take about 3 minutes to read: dense, revision style, every line useful.

Topic: "{t['topic']}" (track: {t['track']}).
Reader: {who}
{lang_rule}

Be accurate and practical: cite real standards (IEC 61131-3, IEC 60204-1, ISO 13849 and so on) and real vendor examples (Siemens, Rockwell, Mitsubishi, Omron, ABB, FANUC and so on) only where they help, with correct units. Plain text, no markdown.

Length limits for each field:
- title: at most 8 words
- summary: one sentence with the core takeaway
- why_it_matters: one short sentence about the impact on the shop floor
- key_points: exactly 4 bullets, each at most 22 words
- field_example: a one-sentence realistic plant or machine situation, and exactly 3 steps an engineer takes, each at most 15 words
- numbers: a worked calculation: a short title, 2-3 calculation lines with units, and a one-sentence result saying what it means
- mistakes: exactly 2, each mistake at most 12 words and its fix at most 15 words
- pro_tip: one sentence of field experience
- quiz: exactly 2 questions, each with 4 short options, "answer" as the index 0-3 of the correct option, and a one-sentence "why"
- glossary: 6-10 entries covering every technical term, abbreviation, protocol, standard or component name used in the card that this reader might not know. "term" must be spelled exactly as it appears in the card text. "meaning" is 2-3 simple sentences: what it is, and where it is used in a real plant or machine.
- try_today: one small practical task the reader can do today (observe, measure, sketch or simulate)
- labels: these section headings translated into the output language: why="Why it matters", points="Key points", floor="On the shop floor", numbers="Quick numbers", mistakes="Avoid these", tip="Pro tip", quiz="Check yourself", terms="Terms", today="Try today"."""


def write_lesson(client: anthropic.Anthropic, t: dict, level: str, lang: str) -> dict | None:
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={
            "effort": "medium",
            "format": {"type": "json_schema", "schema": LESSON_SCHEMA},
        },
        messages=[{"role": "user", "content": prompt_for(t, level, lang)}],
    )
    if response.stop_reason == "refusal":
        print(f"  declined: {level}/{lang} ({response.stop_details})")
        return None
    if response.stop_reason == "max_tokens":
        print(f"  cut off at max_tokens: {level}/{lang}")
        return None
    text = next(b.text for b in response.content if b.type == "text")
    lesson = json.loads(text)
    lesson["quiz"] = [q for q in lesson["quiz"] if 0 <= q["answer"] < len(q["options"])]
    print(f"  ok: {level}/{lang}  in={response.usage.input_tokens} out={response.usage.output_tokens}")
    return lesson


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def save_lesson(n: int, level: str, lang: str, lesson: dict) -> None:
    t = topic_for(n)
    lesson.update({"lesson": n, "level": level, "lang": lang, "track": t["track"], "topic": t["topic"]})
    save_json(lesson_dir(n) / f"{level}-{lang}.json", lesson)


def rebuild_index() -> None:
    """Rebuild lessons/index.json and glossary/<language>.json from every saved lesson."""
    lessons, glossaries = [], {}
    for n in range(1, len(CURRICULUM) + 1):
        d = lesson_dir(n)
        if not d.is_dir():
            continue
        variants = []
        for f in sorted(d.glob("*.json")):
            les = load_json(f, None)
            if not les:
                continue
            variants.append({"level": les["level"], "lang": les["lang"], "title": les["title"], "file": f"lessons/{d.name}/{f.name}"})
            # Every term goes into the language's look-up glossary; beginner wording wins.
            gloss = glossaries.setdefault(les["lang"], {})
            for g in les.get("glossary", []):
                k = g["term"].strip().lower()
                if k and (k not in gloss or (les["level"] == "beginner" and gloss[k]["level"] != "beginner")):
                    gloss[k] = {"term": g["term"].strip(), "meaning": g["meaning"].strip(), "lesson": n, "level": les["level"]}
        if variants:
            lessons.append({**topic_for(n), "variants": variants})
    for lang, gloss in glossaries.items():
        save_json(GLOSSARY / f"{lang}.json", {k: {kk: vv for kk, vv in v.items() if kk != "level"} for k, v in sorted(gloss.items())})
    save_json(LESSONS / "index.json", {
        "updated": dt.datetime.now(TZ).isoformat(timespec="minutes"),
        "of": len(CURRICULUM),
        "levels": LEVELS, "langs": LANGS,
        "topics": [{"track": a, "topic": b} for a, b in CURRICULUM],
        "lessons": lessons,
    })


def wanted_lessons() -> list[int]:
    spec = os.environ.get("SABAQ_LESSONS", "").strip()
    if spec:
        lo, _, hi = spec.partition("-")
        return list(range(int(lo), int(hi or lo) + 1))
    for n in range(1, len(CURRICULUM) + 1):
        if any(not (lesson_dir(n) / f"{lv}-{lg}.json").exists() for lv in LEVELS for lg in LANGS):
            return [n]
    return []


def main() -> int:
    client = anthropic.Anthropic()
    made, failed = 0, 0
    for n in wanted_lessons():
        t = topic_for(n)
        print(f"lesson {n}/{t['of']} - {t['topic']}  (model {MODEL})")
        for level in LEVELS:
            for lang in LANGS:
                if (lesson_dir(n) / f"{level}-{lang}.json").exists():
                    print(f"  exists: {level}/{lang}")
                    continue
                try:
                    lesson = write_lesson(client, t, level, lang)
                except anthropic.RateLimitError:
                    print(f"  rate limited: {level}/{lang}")
                    lesson = None
                except anthropic.APIStatusError as e:
                    print(f"  API error {e.status_code}: {level}/{lang}: {e.message}")
                    lesson = None
                except anthropic.APIConnectionError:
                    print(f"  network error: {level}/{lang}")
                    lesson = None
                if lesson is None:
                    failed += 1
                    continue
                save_lesson(n, level, lang, lesson)
                made += 1
    rebuild_index()
    print(f"made {made}, failed {failed}")
    return 1 if failed and not made else 0


if __name__ == "__main__":
    sys.exit(main())
