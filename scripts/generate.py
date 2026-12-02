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
    ("Industrial Networks", "Modbus RTU over RS-485: wiring, termination and addressing"),
    ("PLC Basics", "Scan cycle of a PLC: input read, logic solve, output write"),
    ("Sensors", "NPN vs PNP sensors and sinking vs sourcing I/O"),
    ("Electronics", "Relays vs contactors vs solid-state relays: choosing the right switch"),
    ("Motors & Drives", "Star-delta starting vs DOL vs soft starter for induction motors"),
    ("PLC Programming", "Ladder logic latching: seal-in circuits vs SET/RESET coils"),
    ("Robotics", "Robot coordinate frames: world, base, tool (TCP) and user frames"),
    ("Sensors", "Inductive, capacitive and photoelectric proximity sensors compared"),
    ("Control Theory", "PID control explained with a real temperature loop"),
    ("Motors & Drives", "VFD fundamentals: V/f control, carrier frequency and parameters to set first"),
    ("Electronics", "24 V DC control panel power: SMPS sizing, fusing and 0 V grounding"),
    ("Safety", "Emergency stop circuits, safety relays and Category/PL basics (ISO 13849)"),
    ("Sensors", "4-20 mA current loops: why live zero, 2-wire vs 4-wire transmitters"),
    ("PLC Programming", "Timers and counters: TON, TOF, TP, CTU in IEC 61131-3"),
    ("Motion Control", "Stepper vs servo motors: when to use which"),
    ("Industrial Networks", "PROFINET vs EtherNet/IP vs EtherCAT: what actually differs"),
    ("Robotics", "Robot kinematics: forward vs inverse kinematics in practice"),
    ("Electronics", "Optocouplers and isolation in industrial I/O"),
    ("Pneumatics", "Solenoid valves 3/2 and 5/2, cylinders and flow control"),
    ("SCADA & HMI", "Designing an HMI screen operators can actually use (ISA-101 ideas)"),
    ("Sensors", "Encoders: incremental vs absolute, A/B/Z channels and resolution"),
    ("Control Theory", "Tuning a PID loop on site: Ziegler-Nichols and practical shortcuts"),
    ("PLC Programming", "Analog scaling: raw counts to engineering units"),
    ("Electrical", "Reading electrical schematics and panel wiring diagrams (IEC symbols)"),
    ("Motion Control", "Servo tuning: position, velocity and current loops"),
    ("Industrial Networks", "OPC UA: what it is and why IIoT projects use it"),
    ("Robotics", "Robot end-effectors: vacuum, pneumatic and electric grippers"),
    ("Electronics", "EMI/EMC in control panels: shielding, cable routing and ferrites"),
    ("Safety", "Lockout-tagout and safe commissioning practices"),
    ("Sensors", "Load cells and strain gauges: wiring, excitation and signal conditioning"),
    ("PLC Programming", "State machines in PLC code for sequential processes"),
    ("Motors & Drives", "Motor nameplate reading and protection: overload, MPCB, thermistor"),
    ("Machine Vision", "Machine vision basics: lighting, lenses and pass/fail inspection"),
    ("Industrial Networks", "Industrial Ethernet troubleshooting: IP, subnet, managed switches"),
    ("Robotics", "Collaborative robots: power and force limiting (ISO/TS 15066)"),
    ("Electronics", "MOSFET and transistor drivers for solenoids and inductive loads (flyback diodes)"),
    ("Control Theory", "Open loop vs closed loop and feedforward control"),
    ("Embedded", "Microcontrollers vs PLCs: when an ESP32/STM32 makes sense in industry"),
    ("Maintenance", "Predictive maintenance: vibration, temperature and current signature"),
    ("PLC Programming", "Function blocks and reusable code structure"),
    ("Sensors", "Temperature sensing: thermocouples vs RTD PT100"),
    ("Robotics", "AGVs and AMRs: navigation, safety scanners and fleet management"),
    ("IIoT", "Edge gateways and MQTT for sending machine data to the cloud"),
    ("Motion Control", "Ball screws, belts and gearboxes: converting motor torque to linear force"),
    ("Electrical", "Earthing, PE and bonding in industrial panels"),
    ("SCADA & HMI", "Alarm management: priorities, shelving and avoiding alarm floods"),
    ("Robotics", "Robot programming: teach pendant, offline programming and simulation"),
    ("Maintenance", "Troubleshooting a machine that stopped: a systematic fault-finding method"),
    ("Electrical", "Three-phase power basics: line vs phase voltage, star and delta"),
    ("Electronics", "Multimeter skills: measuring voltage, current, continuity and diodes safely"),
    ("Sensors", "Ultrasonic and laser distance sensors"),
    ("PLC Programming", "Structured Text basics in IEC 61131-3"),
    ("PLC Basics", "PLC I/O modules: digital, analog, high-speed counters and remote I/O"),
    ("Motors & Drives", "VFD braking: braking resistors, DC injection and regenerative units"),
    ("Industrial Networks", "IO-Link: smart sensors over a standard 3-wire cable"),
    ("Robotics", "Reading a robot datasheet: payload, reach and repeatability"),
    ("Safety", "Safety light curtains and safety distance calculation (ISO 13855)"),
    ("Control Theory", "Cascade and ratio control"),
    ("Pneumatics", "Compressed air preparation: FRL units, pressure and air consumption"),
    ("Hydraulics", "Hydraulic basics: pumps, valves, cylinders and pressure to force"),
    ("Electronics", "Op-amps in signal conditioning: buffers, amplifiers and filters"),
    ("Embedded", "ADC and DAC: resolution, sampling rate and aliasing"),
    ("Embedded", "UART, SPI and I2C: board-level communication"),
    ("SCADA & HMI", "SCADA architecture: tags, historians and redundancy"),
    ("IIoT", "OEE: availability, performance and quality"),
    ("Motion Control", "Homing, limit switches and soft limits"),
    ("Motion Control", "Electronic gearing and camming"),
    ("Robotics", "Robot to PLC handshaking: I/O signals and interlocks"),
    ("Machine Vision", "Barcode and 2D code reading: Data Matrix and QR"),
    ("Sensors", "Pressure and flow measurement: transmitters and flowmeters"),
    ("Sensors", "Level measurement: float, radar, ultrasonic and hydrostatic"),
    ("Electrical", "Cable sizing and voltage drop"),
    ("Electrical", "Circuit breakers vs fuses: MCB and MCCB trip curves and selectivity"),
    ("Electrical", "Power factor and capacitor banks"),
    ("Motors & Drives", "Servo drives vs VFDs: what is actually different"),
    ("Motors & Drives", "BLDC and PMSM motors: field-oriented control basics"),
    ("PLC Programming", "PLC data types and memory: BOOL, INT, DINT, REAL and addressing"),
    ("PLC Programming", "Writing robust interlock and alarm logic"),
    ("PLC Programming", "Backups, version control and commenting PLC projects"),
    ("Safety", "SIL vs PL: IEC 62061 and IEC 61508 basics"),
    ("Safety", "Machine risk assessment with ISO 12100"),
    ("Industrial Networks", "CAN bus and CANopen"),
    ("Industrial Networks", "OT cybersecurity basics: network zones and IEC 62443"),
    ("Robotics", "Robot motion types: joint, linear and circular moves"),
    ("Robotics", "Robot calibration and teaching the TCP"),
    ("Control Theory", "Sensor noise and filtering: moving average and first-order filters"),
    ("Maintenance", "Root cause analysis: 5 Whys and fishbone diagrams"),
    ("IIoT", "Digital twins and virtual commissioning"),
    ("Electronics", "Inside a drive: rectifier, DC bus and IGBT inverter"),
    ("Maintenance", "Commissioning a machine: I/O check, FAT, SAT and handover"),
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
