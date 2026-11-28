#!/usr/bin/env python3
"""
DEFUSE THE Q! — Unified Linux MPU Backend for Arduino UNO Q (and Laptop Simulator)
- Runs inside Arduino App Lab via `arduino.app_utils` (`App`, `Bridge`) when on UNO Q.
- Automatically falls back to pure-Python HTTP server + Hardware Simulator when run locally.
- Integrates Google Gemini 2.5 Flash for dynamic missions, riddles, and debriefs.
"""

import json
import os
import random
import threading
import time
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    from arduino.app_utils import App, Bridge  # type: ignore
    HAS_UNO_Q_BRIDGE = True
except ImportError:
    App = None
    Bridge = None
    HAS_UNO_Q_BRIDGE = False

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
PORT = int(os.environ.get("PORT", "8000"))
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_ENDPOINT = (
    f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
)

# Shared hardware enums matching sketch/sketch.ino
GLYPHS = {
    0: "IDLE",
    1: "BOLT",
    2: "CROSS",
    3: "ARROW_R",
    4: "DIAMOND",
    5: "SKULL",
    6: "CHECK",
    7: "BOOM",
}

COLORS = {
    0: "OFF",
    1: "RED",
    2: "GREEN",
    3: "BLUE",
    4: "YELLOW",
    5: "CYAN",
    6: "MAGENTA",
    7: "WHITE",
}

PULSE_MODES = {
    0: "STEADY",
    1: "SLOW_PULSE",
    2: "FAST_PULSE",
    3: "STRIKE_FLASH",
}

# Exact 8x13 bitmaps mirrored from sketch/sketch.ino for the web Hardware Mirror
GLYPH_BITMAPS = {
    0: [
        0,0,0,0,1,1,1,1,1,0,0,0,0,
        0,0,0,1,0,0,0,0,0,1,0,0,0,
        0,0,1,0,0,0,1,0,0,0,1,0,0,
        0,0,1,0,0,0,0,0,0,0,1,0,0,
        0,0,1,0,0,0,0,1,0,0,1,0,0,
        0,0,1,0,0,0,0,0,1,0,1,0,0,
        0,0,0,1,0,0,0,0,0,1,0,0,0,
        0,0,0,0,1,1,1,1,1,0,1,0,0,
    ],
    1: [
        0,0,0,0,0,0,1,1,1,0,0,0,0,
        0,0,0,0,0,1,1,1,0,0,0,0,0,
        0,0,0,0,1,1,1,0,0,0,0,0,0,
        0,0,0,1,1,1,1,1,1,1,0,0,0,
        0,0,0,0,0,0,1,1,1,0,0,0,0,
        0,0,0,0,0,1,1,1,0,0,0,0,0,
        0,0,0,0,1,1,0,0,0,0,0,0,0,
        0,0,0,1,1,0,0,0,0,0,0,0,0,
    ],
    2: [
        0,0,0,0,0,1,1,1,0,0,0,0,0,
        0,0,0,0,0,1,1,1,0,0,0,0,0,
        0,0,1,1,1,1,1,1,1,1,1,0,0,
        0,0,1,1,1,1,1,1,1,1,1,0,0,
        0,0,1,1,1,1,1,1,1,1,1,0,0,
        0,0,0,0,0,1,1,1,0,0,0,0,0,
        0,0,0,0,0,1,1,1,0,0,0,0,0,
        0,0,0,0,0,0,0,0,0,0,0,0,0,
    ],
    3: [
        0,0,0,0,0,0,0,1,0,0,0,0,0,
        0,0,0,0,0,0,0,1,1,0,0,0,0,
        0,1,1,1,1,1,1,1,1,1,0,0,0,
        0,1,1,1,1,1,1,1,1,1,1,0,0,
        0,1,1,1,1,1,1,1,1,1,1,0,0,
        0,1,1,1,1,1,1,1,1,1,0,0,0,
        0,0,0,0,0,0,0,1,1,0,0,0,0,
        0,0,0,0,0,0,0,1,0,0,0,0,0,
    ],
    4: [
        0,0,0,0,0,0,1,0,0,0,0,0,0,
        0,0,0,0,0,1,1,1,0,0,0,0,0,
        0,0,0,0,1,1,0,1,1,0,0,0,0,
        0,0,0,1,1,0,0,0,1,1,0,0,0,
        0,0,0,1,1,0,0,0,1,1,0,0,0,
        0,0,0,0,1,1,0,1,1,0,0,0,0,
        0,0,0,0,0,1,1,1,0,0,0,0,0,
        0,0,0,0,0,0,1,0,0,0,0,0,0,
    ],
    5: [
        0,0,0,0,1,1,1,1,1,0,0,0,0,
        0,0,0,1,1,1,1,1,1,1,0,0,0,
        0,0,0,1,0,1,1,1,0,1,0,0,0,
        0,0,0,1,0,1,1,1,0,1,0,0,0,
        0,0,0,1,1,1,0,1,1,1,0,0,0,
        0,0,0,0,1,1,1,1,1,0,0,0,0,
        0,0,0,0,1,0,1,0,1,0,0,0,0,
        0,0,0,0,0,0,0,0,0,0,0,0,0,
    ],
    6: [
        0,0,0,0,0,0,0,0,0,0,0,1,0,
        0,0,0,0,0,0,0,0,0,0,1,1,0,
        0,0,0,0,0,0,0,0,0,1,1,0,0,
        0,1,0,0,0,0,0,0,1,1,0,0,0,
        0,1,1,0,0,0,0,1,1,0,0,0,0,
        0,0,1,1,0,0,1,1,0,0,0,0,0,
        0,0,0,1,1,1,1,0,0,0,0,0,0,
        0,0,0,0,1,1,0,0,0,0,0,0,0,
    ],
    7: [
        1,0,1,0,0,0,1,0,0,0,1,0,1,
        0,1,0,1,0,1,1,1,0,1,0,1,0,
        0,0,1,1,1,1,1,1,1,1,1,0,0,
        1,1,1,1,1,0,1,0,1,1,1,1,1,
        1,1,1,1,1,0,1,0,1,1,1,1,1,
        0,0,1,1,1,1,1,1,1,1,1,0,0,
        0,1,0,1,0,1,1,1,0,1,0,1,0,
        1,0,1,0,0,0,1,0,0,0,1,0,1,
    ],
}

DIFFICULTIES = {
    "training": {"seconds": 120, "modules": 3, "label": "LATIHAN (120d / 3 Modul)"},
    "standard": {"seconds": 90, "modules": 4, "label": "STANDAR (90d / 4 Modul)"},
    "chaos": {"seconds": 75, "modules": 5, "label": "KEKACAUAN (75d / 5 Modul)"},
}

FALLBACK_MISSIONS = [
    {
        "codename": "OPERASI DENYUT SILIKON",
        "taunt": "Tik-tok, para hacker. Baca Matrix dengan benar atau papan ini akan hangus!",
    },
    {
        "codename": "PROTOKOL OVERCLOCK",
        "taunt": "Dua otak, tiga kesalahan, nol belas kasihan. Bicara cepat!",
    },
    {
        "codename": "MUATAN PEKANBARU",
        "taunt": "Satu kabel salah dan mesin kopi pun ikut meledak.",
    },
]

FALLBACK_RIDDLES = {
    "RED": "Aku adalah warna bahaya, rambu berhenti, dan peringatan kritis. Potong atau pilih MERAH.",
    "BLUE": "Aku adalah warna laut dalam, fusi dingin, dan kabel Ethernet. Pilih BIRU.",
    "GREEN": "Aku adalah warna build sukses, kode matrix, dan sinyal jalan. Pilih HIJAU.",
    "YELLOW": "Aku adalah warna peringatan tegangan tinggi dan kilat petir. Pilih KUNING.",
}


def call_gemini(api_key: str, system_prompt: str, user_prompt: str, json_mode: bool = True, max_tokens: int = 350):
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.9, "maxOutputTokens": max_tokens},
    }
    if json_mode:
        payload["generationConfig"]["responseMimeType"] = "application/json"

    req = urllib.request.Request(
        GEMINI_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    parts = raw["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts).strip()


def generate_mission_pack(api_key: str, target_answer: str, glyph_name: str, led3_name: str):
    """Fetch a mission codename, bomb taunt, and clever riddle tied to target_answer."""
    fallback = dict(random.choice(FALLBACK_MISSIONS))
    fallback_riddle = FALLBACK_RIDDLES[target_answer]
    if not api_key:
        return {
            "source": "fallback",
            "codename": fallback["codename"],
            "taunt": fallback["taunt"],
            "riddle": fallback_riddle,
        }

    sys_prompt = (
        "Kamu adalah Bomb AI dalam 'Defuse the Q!', game defusal bom co-op di Arduino UNO Q. "
        "Kembalikan HANYA JSON dengan kunci: codename (<=32 karakter), taunt (<=110 karakter), riddle (<=150 karakter). "
        "Riddle HARUS menunjuk unik ke warna jawaban yang ditentukan TANPA menyebutkan kata warna itu sendiri. "
        "Gunakan BAHASA INDONESIA untuk semua teks."
    )
    user_prompt = (
        f"Hardware menunjukkan Matrix={glyph_name}, LED3={led3_name}. "
        f"Buat codename misi yang dramatis, taunt singkat yang lucu, dan riddle cerdas yang jawabannya adalah '{target_answer}' "
        "(pilih dari MERAH/RED, BIRU/BLUE, HIJAU/GREEN, KUNING/YELLOW, jangan tulis kata warna itu di riddle)."
    )
    try:
        text = call_gemini(api_key, sys_prompt, user_prompt, json_mode=True, max_tokens=260)
        parsed = json.loads(text)
        riddle = str(parsed.get("riddle", fallback_riddle))[:180].strip()
        if target_answer.lower() in riddle.lower():
            riddle = fallback_riddle
        return {
            "source": "gemini",
            "codename": str(parsed.get("codename", fallback["codename"]))[:36].strip(),
            "taunt": str(parsed.get("taunt", fallback["taunt"]))[:130].strip(),
            "riddle": riddle or fallback_riddle,
        }
    except Exception as exc:
        return {
            "source": "fallback",
            "error": str(exc),
            "codename": fallback["codename"],
            "taunt": fallback["taunt"],
            "riddle": fallback_riddle,
        }


def generate_debrief(api_key: str, won: bool, time_left: int, strikes: int, codename: str):
    if not api_key:
        if won:
            return (
                f"Misi {codename} DIJINAKKAN dengan sisa {time_left} detik dan {strikes} kesalahan! "
                "Kerja tim sempurna antara Penjinah dan Para Ahli."
            )
        return (
            f"KABOOM saat misi {codename}! {strikes} kesalahan tersisa. "
            "Perbaiki komunikasi kalian sebelum ronde berikutnya!"
        )
    sys_prompt = (
        "Kamu adalah Komandan Q yang memberikan debrief setelah aksi, lucu dan singkat 2 kalimat "
        "untuk game defusal bom co-op Arduino UNO Q (maks 200 karakter). Gunakan Bahasa Indonesia."
    )
    user_prompt = f"Misi={codename}, Menang={won}, SisaWaktu={time_left}d, Kesalahan={strikes}/3."
    try:
        return call_gemini(api_key, sys_prompt, user_prompt, json_mode=False, max_tokens=120)[:240]
    except Exception:
        return (
            f"{'DEFUSED' if won else 'DETONATED'} — {codename} ({time_left}s left, {strikes} strikes)."
        )


def _rand_pin():
    return "".join(str(random.randint(1, 9)) for _ in range(3))


def build_modules(count: int, riddle_text_provider):
    """
    Build `count` uniquely solvable co-op modules.
    Each module embeds exact hardware display state + Expert Manual rules (with decoys)
    so the Defuser must describe the UNO Q hardware and Experts deduce the exact action.
    """
    active_glyphs = [1, 2, 3, 4, 5]  # BOLT, CROSS, ARROW_R, DIAMOND, SKULL
    wire_colors = ["RED", "BLUE", "GREEN", "YELLOW"]
    led_choices = [1, 2, 3, 4, 5, 6]  # RED, GREEN, BLUE, YELLOW, CYAN, MAGENTA
    freq_buttons = ["ALPHA", "BETA", "GAMMA", "OMEGA"]

    modules = []
    # Guarantee variety across module kinds
    kinds_pool = ["wire_matrix", "cipher_keypad", "frequency_sync", "gemini_riddle", "wire_matrix"]
    chosen_kinds = kinds_pool[:count]

    for idx, kind in enumerate(chosen_kinds):
        glyph_id = random.choice(active_glyphs)
        led3_id = random.choice(led_choices)
        led4_id = random.choice(led_choices)
        pulse_id = random.choice([0, 2])  # STEADY or FAST_PULSE (very distinct on hardware!)

        glyph_name = GLYPHS[glyph_id]
        led3_name = COLORS[led3_id]
        led4_name = COLORS[led4_id]
        pulse_name = PULSE_MODES[pulse_id]

        if kind == "wire_matrix":
            answer = random.choice(wire_colors)
            other_wires = [w for w in wire_colors if w != answer]
            other_glyphs = [GLYPHS[g] for g in active_glyphs if g != glyph_id]
            other_leds = [COLORS[c] for c in led_choices if c != led3_id]
            alt_pulse = "FAST_PULSE" if pulse_id == 0 else "STEADY"

            rules = [
                f"JIKA Matrix menunjukkan {glyph_name} DAN LED3 adalah {led3_name} DAN kedip adalah {pulse_name} → Potong {answer}.",
                f"JIKA Matrix menunjukkan {glyph_name} DAN kedip adalah {alt_pulse} → Potong {other_wires[0]}.",
                f"JIKA Matrix menunjukkan {other_glyphs[0]} DAN LED4 adalah {led4_name} → Potong {other_wires[1]}.",
                f"JIKA LED3 adalah {other_leds[0]} → Potong {other_wires[2]}.",
            ]
            random.shuffle(rules)
            modules.append({
                "index": idx + 1,
                "kind": "wire_matrix",
                "title": f"Modul {idx + 1}: Kabel Matrix",
                "glyphId": glyph_id,
                "led3": led3_id,
                "led4": led4_id,
                "pulseMode": pulse_id,
                "expected": answer,
                "timingRule": "ANY",
                "manualRules": rules,
                "expertNote": "Tanya Penjinah: simbol Matrix apa, warna LED3, dan kecepatan kedip?",
            })

        elif kind == "cipher_keypad":
            answer_pin = _rand_pin()
            decoy_pins = set()
            while len(decoy_pins) < 3:
                p = _rand_pin()
                if p != answer_pin:
                    decoy_pins.add(p)
            decoys = list(decoy_pins)
            alt_pulse = "FAST_PULSE" if pulse_id == 0 else "STEADY"
            other_glyph = random.choice([GLYPHS[g] for g in active_glyphs if g != glyph_id])
            other_led4 = random.choice([COLORS[c] for c in led_choices if c != led4_id])

            rules = [
                f"Matrix {glyph_name} + {pulse_name} + LED4 {led4_name} → Masukkan PIN {answer_pin}.",
                f"Matrix {glyph_name} + {alt_pulse} → Masukkan PIN {decoys[0]}.",
                f"Matrix {other_glyph} + LED4 {led4_name} → Masukkan PIN {decoys[1]}.",
                f"Simbol Apapun + LED4 {other_led4} → Masukkan PIN {decoys[2]}.",
            ]
            random.shuffle(rules)
            modules.append({
                "index": idx + 1,
                "kind": "cipher_keypad",
                "title": f"Modul {idx + 1}: Keypad Sandi",
                "glyphId": glyph_id,
                "led3": led3_id,
                "led4": led4_id,
                "pulseMode": pulse_id,
                "expected": answer_pin,
                "timingRule": "ANY",
                "manualRules": rules,
                "expertNote": "Tanya Penjinah: simbol Matrix, kecepatan kedip, dan warna LED4?",
            })

        elif kind == "frequency_sync":
            answer_btn = random.choice(freq_buttons)
            other_btns = [b for b in freq_buttons if b != answer_btn]
            timing_rule = random.choice(["EVEN", "ODD"])
            timing_text = (
                "saat timer berakhir digit GENAP (0,2,4,6,8)"
                if timing_rule == "EVEN"
                else "saat timer berakhir digit GANJIL (1,3,5,7,9)"
            )
            other_timing = "ODD" if timing_rule == "EVEN" else "EVEN"
            other_led3 = random.choice([COLORS[c] for c in led_choices if c != led3_id])
            other_led4 = random.choice([COLORS[c] for c in led_choices if c != led4_id])

            rules = [
                f"LED3 adalah {led3_name} DAN LED4 adalah {led4_name} → Tekan {answer_btn} {timing_text}.",
                f"LED3 adalah {other_led3} DAN LED4 adalah {led4_name} → Tekan {other_btns[0]} saat timer {other_timing}.",
                f"LED3 adalah {led3_name} DAN LED4 adalah {other_led4} → Tekan {other_btns[1]} kapan saja.",
                f"Matrix adalah {GLYPHS[random.choice([g for g in active_glyphs if g != glyph_id])]} + LED3 {other_led3} → Tekan {other_btns[2]}.",
            ]
            random.shuffle(rules)
            modules.append({
                "index": idx + 1,
                "kind": "frequency_sync",
                "title": f"Modul {idx + 1}: Sinkronisasi Resonansi",
                "glyphId": glyph_id,
                "led3": led3_id,
                "led4": led4_id,
                "pulseMode": pulse_id,
                "expected": answer_btn,
                "timingRule": timing_rule,
                "manualRules": rules,
                "expertNote": "Cocokkan warna LED3 DAN LED4, lalu perhatikan digit hitung mundur!",
            })

        else:  # gemini_riddle
            answer = random.choice(wire_colors)
            riddle_pack = riddle_text_provider(answer, glyph_name, led3_name)
            rules = [
                f"KUNCI GEMINI AI — PETUNJUK: \"{riddle_pack['riddle']}\"",
                f"Cek Hardware: Pastikan Matrix menunjukkan {glyph_name} sebelum memilih warna kabel!",
            ]
            modules.append({
                "index": idx + 1,
                "kind": "gemini_riddle",
                "title": f"Modul {idx + 1}: Kunci Gemini AI",
                "glyphId": glyph_id,
                "led3": led3_id,
                "led4": led4_id,
                "pulseMode": pulse_id,
                "expected": answer,
                "timingRule": "ANY",
                "manualRules": rules,
                "expertNote": "Bacakan petunjuk Gemini dengan keras dan beritahu Penjinah warna kabel yang cocok!",
                "missionMeta": riddle_pack,
            })

    return modules


class BombGameEngine:
    def __init__(self):
        self.lock = threading.Lock()
        self.status = "IDLE"  # IDLE, ARMED, DEFUSED, EXPLODED
        self.difficulty = "standard"
        self.codename = "SIAGA — SIAP UNTUK DIPASANG"
        self.taunt = "Hubungkan HP ke URL Wi-Fi ini, pilih Penjinah vs Ahli, dan Pasang Bomnya!"
        self.ai_source = "fallback"
        self.debrief = ""
        self.total_seconds = 90
        self.end_time = 0.0
        self.final_time_left = 90
        self.strikes = 0
        self.max_strikes = 3
        self.modules = []
        self.current_idx = 0
        self.last_event = {"id": 0, "type": "INIT", "message": "System online."}
        self.strike_flash_until = 0.0

        # Current hardware representation
        self.hw = {
            "glyphId": 0,
            "led3": 5,  # CYAN
            "led4": 3,  # BLUE
            "pulseMode": 1,  # SLOW_PULSE
            "strikes": 0,
        }
        self._push_hardware()

    def _push_hardware(self):
        """Send current LED Matrix & RGB LED state to STM32 MCU via Bridge if available."""
        if HAS_UNO_Q_BRIDGE and Bridge is not None:
            try:
                Bridge.call(
                    "set_bomb_state",
                    int(self.hw["glyphId"]),
                    int(self.hw["led3"]),
                    int(self.hw["led4"]),
                    int(self.hw["pulseMode"]),
                    int(self.hw["strikes"]),
                )
            except Exception as exc:
                print(f"[Bridge Warning] {exc}")

    def _sync_hardware_to_module(self):
        if self.status == "ARMED" and self.current_idx < len(self.modules):
            mod = self.modules[self.current_idx]
            pulse = 3 if time.time() < self.strike_flash_until else mod["pulseMode"]
            self.hw = {
                "glyphId": mod["glyphId"],
                "led3": mod["led3"],
                "led4": mod["led4"],
                "pulseMode": pulse,
                "strikes": self.strikes,
            }
        elif self.status == "DEFUSED":
            self.hw = {"glyphId": 6, "led3": 2, "led4": 2, "pulseMode": 0, "strikes": self.strikes}
        elif self.status == "EXPLODED":
            self.hw = {"glyphId": 7, "led3": 1, "led4": 1, "pulseMode": 2, "strikes": self.strikes}
        else:
            self.hw = {"glyphId": 0, "led3": 5, "led4": 3, "pulseMode": 1, "strikes": 0}
        self._push_hardware()

    def start_mission(self, difficulty: str, api_key: str):
        cfg = DIFFICULTIES.get(difficulty, DIFFICULTIES["standard"])
        mission_cache = {}

        def provide_riddle(answer: str, glyph_name: str, led3_name: str):
            pack = generate_mission_pack(api_key, answer, glyph_name, led3_name)
            mission_cache["pack"] = pack
            return pack

        modules = build_modules(cfg["modules"], provide_riddle)
        if "pack" not in mission_cache:
            mission_cache["pack"] = generate_mission_pack(api_key, "RED", "BOLT", "BLUE")

        with self.lock:
            self.status = "ARMED"
            self.difficulty = difficulty if difficulty in DIFFICULTIES else "standard"
            self.total_seconds = cfg["seconds"]
            self.end_time = time.time() + self.total_seconds
            self.final_time_left = self.total_seconds
            self.strikes = 0
            self.modules = modules
            self.current_idx = 0
            self.debrief = ""
            self.strike_flash_until = 0.0
            self.codename = mission_cache["pack"]["codename"]
            self.taunt = mission_cache["pack"]["taunt"]
            self.ai_source = mission_cache["pack"]["source"]
            self.last_event = {
                "id": int(time.time() * 1000),
                "type": "ARMED",
                "message": f"{self.codename} armed! {len(modules)} modules active.",
            }
            self._sync_hardware_to_module()

    def tick(self, api_key_for_debrief: str = ""):
        with self.lock:
            if self.status != "ARMED":
                return
            now = time.time()
            remaining = max(0, int(round(self.end_time - now)))
            if self.strike_flash_until > 0 and now >= self.strike_flash_until:
                self.strike_flash_until = 0.0
                self._sync_hardware_to_module()
            if remaining <= 0:
                self.status = "EXPLODED"
                self.final_time_left = 0
                self.last_event = {
                    "id": int(now * 1000),
                    "type": "BOOM",
                    "message": "TIME EXPIRED — THE Q DETONATED!",
                }
                self._sync_hardware_to_module()
                codename = self.codename
                strikes = self.strikes
            else:
                return
        debrief = generate_debrief(api_key_for_debrief, False, 0, strikes, codename)
        with self.lock:
            self.debrief = debrief

    def submit_action(self, kind: str, value: str, api_key: str = ""):
        trigger_debrief = None
        with self.lock:
            if self.status != "ARMED" or self.current_idx >= len(self.modules):
                return {"ok": False, "error": "Bomb is not armed."}

            now = time.time()
            time_left = max(0, int(round(self.end_time - now)))
            if time_left <= 0:
                self.status = "EXPLODED"
                self.final_time_left = 0
                self._sync_hardware_to_module()
                return {"ok": False, "error": "Time expired!"}

            mod = self.modules[self.current_idx]
            val_clean = str(value).strip().upper()

            if mod["kind"] != kind:
                correct = False
                reason = f"Wrong panel! Active module is {mod['title']}."
            else:
                expected = str(mod["expected"]).upper()
                timing_ok = True
                if mod["timingRule"] == "EVEN":
                    timing_ok = (time_left % 2 == 0)
                elif mod["timingRule"] == "ODD":
                    timing_ok = (time_left % 2 == 1)

                if val_clean == expected and timing_ok:
                    correct = True
                    reason = f"{mod['title']} DISARMED!"
                elif val_clean == expected and not timing_ok:
                    correct = False
                    reason = f"Wrong timing! Required {mod['timingRule']} timer digit (was {time_left}s)."
                else:
                    correct = False
                    reason = f"Wrong input ({val_clean}) on {mod['title']}!"

            if correct:
                self.current_idx += 1
                if self.current_idx >= len(self.modules):
                    self.status = "DEFUSED"
                    self.final_time_left = time_left
                    self.last_event = {
                        "id": int(now * 1000),
                        "type": "DEFUSED",
                        "message": f"ALL MODULES CLEARED! {time_left}s remaining!",
                    }
                    self._sync_hardware_to_module()
                    trigger_debrief = (True, time_left, self.strikes, self.codename)
                else:
                    self.last_event = {
                        "id": int(now * 1000),
                        "type": "MODULE_OK",
                        "message": reason,
                    }
                    self._sync_hardware_to_module()
            else:
                self.strikes += 1
                self.end_time -= 15  # 15s time penalty on strike
                new_left = max(0, int(round(self.end_time - now)))
                self.strike_flash_until = now + 1.2
                if self.strikes >= self.max_strikes or new_left <= 0:
                    self.status = "EXPLODED"
                    self.final_time_left = 0
                    self.last_event = {
                        "id": int(now * 1000),
                        "type": "BOOM",
                        "message": f"STRIKE {self.strikes}! {reason} KABOOM!",
                    }
                    self._sync_hardware_to_module()
                    trigger_debrief = (False, 0, self.strikes, self.codename)
                else:
                    self.last_event = {
                        "id": int(now * 1000),
                        "type": "STRIKE",
                        "message": f"STRIKE {self.strikes}/3 (-15s): {reason}",
                    }
                    self._sync_hardware_to_module()

        if trigger_debrief is not None:
            won, t_left, st, cname = trigger_debrief
            debrief = generate_debrief(api_key, won, t_left, st, cname)
            with self.lock:
                self.debrief = debrief

        return {"ok": True, "state": self.get_state()}

    def reset(self):
        with self.lock:
            self.status = "IDLE"
            self.codename = "STANDBY — READY TO ARM"
            self.taunt = "Connect phones to this Wi-Fi URL, pick Defuser vs Expert, and Arm the Q!"
            self.debrief = ""
            self.strikes = 0
            self.modules = []
            self.current_idx = 0
            self.last_event = {"id": int(time.time() * 1000), "type": "RESET", "message": "Bomb reset."}
            self._sync_hardware_to_module()

    def get_state(self) -> dict:
        with self.lock:
            now = time.time()
            if self.status == "ARMED":
                time_left = max(0, int(round(self.end_time - now)))
            elif self.status in ("DEFUSED", "EXPLODED"):
                time_left = self.final_time_left
            else:
                time_left = DIFFICULTIES.get(self.difficulty, DIFFICULTIES["standard"])["seconds"]

            active_mod = (
                self.modules[self.current_idx]
                if self.status == "ARMED" and self.current_idx < len(self.modules)
                else None
            )

            # Sanitized manual data for Experts (never leaks expected answer directly!)
            manual_modules = [
                {
                    "index": m["index"],
                    "kind": m["kind"],
                    "title": m["title"],
                    "rules": m["manualRules"],
                    "expertNote": m["expertNote"],
                    "solved": (idx < self.current_idx) or (self.status == "DEFUSED"),
                }
                for idx, m in enumerate(self.modules)
            ]

            return {
                "status": self.status,
                "difficulty": self.difficulty,
                "codename": self.codename,
                "taunt": self.taunt,
                "aiSource": self.ai_source,
                "debrief": self.debrief,
                "timeLeft": time_left,
                "totalSeconds": self.total_seconds,
                "strikes": self.strikes,
                "maxStrikes": self.max_strikes,
                "currentModuleIndex": self.current_idx,
                "totalModules": len(self.modules),
                "activeModule": {
                    "index": active_mod["index"],
                    "kind": active_mod["kind"],
                    "title": active_mod["title"],
                }
                if active_mod
                else None,
                "manualModules": manual_modules,
                "hardware": {
                    "unoQConnected": HAS_UNO_Q_BRIDGE,
                    "glyphId": self.hw["glyphId"],
                    "glyphName": GLYPHS.get(self.hw["glyphId"], "IDLE"),
                    "matrixBits": GLYPH_BITMAPS.get(self.hw["glyphId"], GLYPH_BITMAPS[0]),
                    "led3": COLORS.get(self.hw["led3"], "OFF"),
                    "led4": COLORS.get(self.hw["led4"], "OFF"),
                    "pulseMode": PULSE_MODES.get(self.hw["pulseMode"], "STEADY"),
                    "strikes": self.hw["strikes"],
                },
                "lastEvent": self.last_event,
            }


GAME = BombGameEngine()


class DefuseHttpHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ASSETS_DIR), **kwargs)

    def log_message(self, format, *args):
        pass  # Keep console clean during 300ms polling

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _send_json(self, status: int, payload: dict):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0 or length > 65536:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            return {}

    def _api_key(self) -> str:
        hdr = (self.headers.get("X-Gemini-Key") or "").strip()
        return hdr or os.environ.get("GEMINI_API_KEY", "").strip()

    def do_GET(self):
        if self.path == "/api/health":
            self._send_json(
                200,
                {
                    "ok": True,
                    "unoQBridge": HAS_UNO_Q_BRIDGE,
                    "geminiModel": GEMINI_MODEL,
                    "serverKeyConfigured": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
                },
            )
            return
        if self.path.startswith("/api/state"):
            GAME.tick(self._api_key())
            self._send_json(200, GAME.get_state())
            return
        super().do_GET()

    def do_POST(self):
        body = self._read_json()
        api_key = self._api_key()

        if self.path == "/api/mission/start":
            difficulty = str(body.get("difficulty", "standard"))
            GAME.start_mission(difficulty, api_key)
            self._send_json(200, {"ok": True, "state": GAME.get_state()})
            return

        if self.path == "/api/action":
            kind = str(body.get("kind", ""))
            value = str(body.get("value", ""))
            res = GAME.submit_action(kind, value, api_key)
            self._send_json(200 if res.get("ok") else 400, res)
            return

        if self.path == "/api/mission/reset":
            GAME.reset()
            self._send_json(200, {"ok": True, "state": GAME.get_state()})
            return

        self._send_json(404, {"error": "Unknown endpoint"})


def start_http_server():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), DefuseHttpHandler)
    mode = "Arduino UNO Q (Bridge Active)" if HAS_UNO_Q_BRIDGE else "Local Simulator Mode"
    print(f"DEFUSE THE Q! running on http://0.0.0.0:{PORT} [{mode}]")
    server.serve_forever()


_BRIDGE_INITIAL_SYNCED = False


def app_setup():
    t = threading.Thread(target=start_http_server, daemon=True)
    t.start()


def app_loop():
    global _BRIDGE_INITIAL_SYNCED
    if not _BRIDGE_INITIAL_SYNCED:
        _BRIDGE_INITIAL_SYNCED = True
        with GAME.lock:
            GAME._push_hardware()
    GAME.tick()
    time.sleep(0.25)


if __name__ == "__main__":
    if HAS_UNO_Q_BRIDGE and App is not None:
        app_setup()
        App.run(user_loop=app_loop)
    else:
        server = ThreadingHTTPServer(("0.0.0.0", PORT), DefuseHttpHandler)
        print(f"DEFUSE THE Q! running at http://127.0.0.1:{PORT} (Simulator Mode)")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down DEFUSE THE Q!")
            server.server_close()
