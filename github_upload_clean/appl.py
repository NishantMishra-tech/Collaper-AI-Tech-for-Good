# === UPGRADED ZERO-GAP EDUCATION ENGINE ===
def get_zero_gap_edu_prompt(user_query: str) -> str:
    return (
        "You are an Expert NCERT/CBSE Curriculum Author and Senior Examiner.\n"
        "USER REQUEST: " + user_query + "\n\n"
        "STRICT RULES (ZERO OMISSIONS):\n"
        "1. If asked for NOTES: Cover 100% of NCERT sub-headings in order, bold every NCERT keyword with clear definitions, include a Master Formula/Theorem/Reaction/Timeline Markdown table, Difference-Between comparison tables, NCERT Activities/Boxes, Memory Tricks, and [GEN_IMAGE: clean labeled educational diagram of core concept].\n"
        "2. If asked for a WORKSHEET: Create Section A (10 MCQs + Assertion-Reason), Section B (6 Fill in Blanks/True-False), Section C (4 Very Short), Section D (3 Short/Numericals), Section E (1 Case-Based), Section F (HOTS/Diagram), followed by a COMPLETE STEP-BY-STEP ANSWER KEY.\n"
        "3. If asked for a SAMPLE PAPER / TEST PAPER: Create an official CBSE-pattern paper (Sections A, B, C, D, E with internal OR choices and marks) followed by a COMPLETE CBSE MARKING SCHEME.\n"
        "4. Never skip a single formula, date, reaction, or subtopic."
    )
import time
import socket
_orig_gai = socket.getaddrinfo
socket.getaddrinfo = lambda *a, **k: [r for r in _orig_gai(*a, **k) if r[0] == socket.AF_INET] or _orig_gai(*a, **k)
import os
os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGS"] = "--auto-accept-camera-and-microphone-capture"

import re
import shutil
import json
import base64
import asyncio
import threading
import queue
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime
from pathlib import Path
from nicegui import app, ui, run

try:
    import speech_recognition as sr
except ImportError:
    sr = None

try:
    from ai_backend import FAST_MODELS, PRO_MODELS, generate_fast_image
except ImportError:
    FAST_MODELS = ["gemini-flash-lite-latest", "gemini-flash-latest", "gemma-4-31b-it"]
    PRO_MODELS = ["gemini-flash-latest", "gemini-pro-latest", "gemma-4-31b-it"]
    generate_fast_image = None

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = next((f for f in [BASE_DIR / "appol.env", BASE_DIR / ".env", BASE_DIR / "app.env"] if f.exists()), BASE_DIR / "appol.env")
HISTORY_FILE = BASE_DIR / "collaper_history.json"
EXPORTS_DIR = BASE_DIR / "collaper_exports"
EXPORTS_DIR.mkdir(exist_ok=True)

_CACHED_API_KEY = None



def load_all_keys() -> dict:
    keys = {"GEMINI_API_KEY": os.environ.get("GEMINI_API_KEY", ""), "HF_TOKEN": os.environ.get("HF_TOKEN", ""), "CF_ACCOUNT_ID": os.environ.get("CF_ACCOUNT_ID", ""), "CF_API_TOKEN": os.environ.get("CF_API_TOKEN", "")}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#"): continue
            if "=" in line:
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "API_KEY"): keys["GEMINI_API_KEY"] = v
                elif k in keys: keys[k] = v
            elif line.startswith("AIza") and not keys["GEMINI_API_KEY"]: keys["GEMINI_API_KEY"] = line
    return keys

def load_api_key() -> str:
    global _CACHED_API_KEY
    if _CACHED_API_KEY:
        return _CACHED_API_KEY
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                k, v = line.split("=", 1)
                if k.strip() in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "API_KEY"):
                    _CACHED_API_KEY = v.strip().strip('"').strip("'")
                    return _CACHED_API_KEY
            elif line.startswith("AIza"):
                _CACHED_API_KEY = line
                return _CACHED_API_KEY
    _CACHED_API_KEY = os.environ.get("GEMINI_API_KEY", "")
    return _CACHED_API_KEY


def load_history() -> list:
    if HISTORY_FILE.exists():
        try:
            data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except Exception:
            pass
    return []


def save_history(history_data: list) -> None:
    try:
        HISTORY_FILE.write_text(json.dumps(history_data, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def record_and_transcribe_sync() -> tuple:
    if sr is None:
        return False, "SpeechRecognition is not installed."
    recognizer = sr.Recognizer()
    recognizer.pause_threshold = 0.9
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.35)
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=15)
        text = recognizer.recognize_google(audio, language="en-IN")
        return True, text
    except sr.WaitTimeoutError:
        return False, "No speech detected. Try speaking again."
    except sr.UnknownValueError:
        return False, "Could not understand audio. Please try again."
    except sr.RequestError as e:
        return False, f"Voice network error: {e}"
    except Exception as e:
        return False, f"Microphone error: {e}"


def detect_requested_file_format(prompt: str, active_mode: str, selected_doc_format: str) -> str:
    p = prompt.lower()
    if any(k in p for k in ["make ppt", "create ppt", "generate ppt", "as ppt", "form of ppt", "in ppt", "powerpoint", ".pptx", "ppt on", "slides"]):
        return "PPT"
    if any(k in p for k in ["make pdf", "create pdf", "generate pdf", "as pdf", "form of pdf", "in pdf", ".pdf", "pdf on"]):
        return "PDF"
    if any(k in p for k in ["make word", "create word", "generate word", "as word", "form of word", "in word", ".docx", "word doc"]):
        return "WORD"
    if any(k in p for k in ["make excel", "create excel", "generate excel", "as excel", "form of excel", "in excel", ".xlsx", "spreadsheet"]):
        return "EXCEL"
    if active_mode == "doc_studio":
        fmt = selected_doc_format.upper()
        for f in ("PPT", "PDF", "WORD", "EXCEL"):
            if f in fmt:
                return f
    return ""


def is_image_generation_request(prompt: str, flag_enabled: bool) -> bool:
    if flag_enabled:
        return True
    p = prompt.lower().strip()
    phrases = (
        "generate image", "create image", "generate pic", "generate picture",
        "create pic", "create picture", "make pic", "make picture", "make image",
        "draw ", "generate hd ai picture", "generate a pic", "generate an image",
        "generate photo", "create photo",
    )
    return any(p.startswith(ph) or f" {ph}" in f" {p}" for ph in phrases)


def save_file_explorer(src_path: str, default_name: str):
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        ext = Path(default_name).suffix
        dest = filedialog.asksaveasfilename(title="Save File As", initialfile=default_name, defaultextension=ext, filetypes=[(f"{ext.upper().lstrip(chr(46))} File", f"*{ext}"), ("All Files", "*.*")])
        root.destroy()
        if dest:
            shutil.copy2(src_path, dest)
            return dest
        return "CANCELLED"
    except Exception:
        return None

def create_export_file(title: str, content: str, fmt: str) -> tuple:
    safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", title.strip())[:36].strip("_") or "Collaper_Document"
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    clean_lines = [
        ln.replace("**", "").replace("###", "").replace("##", "").replace("#", "").strip()
        for ln in content.splitlines() if ln.strip()
    ]

    if fmt == "PPT":
        try:
            from pptx import Presentation
            from pptx.util import Pt
            prs = Presentation()
            s0 = prs.slides.add_slide(prs.slide_layouts[0])
            s0.shapes.title.text = title[:80]
            if len(s0.placeholders) > 1:
                s0.placeholders[1].text = "Generated by Collaper AI — Tech for Good"
            chunks = [clean_lines[i:i + 5] for i in range(0, len(clean_lines), 5)] or [["Key Points"]]
            for idx, group in enumerate(chunks[:10], 1):
                sl = prs.slides.add_slide(prs.slide_layouts[1])
                sl.shapes.title.text = f"{title[:45]} — Part {idx}"
                tf = sl.placeholders[1].text_frame
                tf.clear()
                for b_idx, line in enumerate(group):
                    p = tf.paragraphs[0] if b_idx == 0 else tf.add_paragraph()
                    p.text = line.lstrip("-•* ")
                    p.font.size = Pt(16)
            out = EXPORTS_DIR / f"{safe_slug}_{stamp}.pptx"
            prs.save(str(out))
            return out.name, str(out)
        except Exception:
            pass

    if fmt == "PDF":
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas
            out = EXPORTS_DIR / f"{safe_slug}_{stamp}.pdf"
            c = canvas.Canvas(str(out), pagesize=A4)
            w, h = A4
            y = h - 55
            c.setFont("Helvetica-Bold", 15)
            c.drawString(45, y, title[:75])
            y -= 20
            c.setFont("Helvetica-Oblique", 9)
            c.drawString(45, y, "Generated by Collaper AI — Tech for Good")
            y -= 25
            c.setFont("Helvetica", 11)
            for raw_ln in clean_lines:
                cur = ""
                for word in raw_ln.split():
                    if len(cur) + len(word) + 1 <= 85:
                        cur = f"{cur} {word}".strip()
                    else:
                        if y < 55:
                            c.showPage()
                            y = h - 55
                            c.setFont("Helvetica", 11)
                        c.drawString(45, y, cur)
                        y -= 16
                        cur = word
                if cur:
                    if y < 55:
                        c.showPage()
                        y = h - 55
                        c.setFont("Helvetica", 11)
                    c.drawString(45, y, cur)
                    y -= 18
            c.save()
            return out.name, str(out)
        except Exception:
            pass

    if fmt == "WORD":
        try:
            from docx import Document
            doc = Document()
            doc.add_heading(title[:80], level=1)
            doc.add_paragraph("Generated by Collaper AI — Tech for Good")
            for ln in clean_lines:
                doc.add_paragraph(ln)
            out = EXPORTS_DIR / f"{safe_slug}_{stamp}.docx"
            doc.save(str(out))
            return out.name, str(out)
        except Exception:
            pass

    if fmt == "EXCEL":
        try:
            import openpyxl
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Collaper Data"
            ws.append(["Section / Item", "Details"])
            for idx, ln in enumerate(clean_lines, 1):
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    ws.append([k.strip(), v.strip()])
                else:
                    ws.append([f"Point {idx}", ln])
            out = EXPORTS_DIR / f"{safe_slug}_{stamp}.xlsx"
            wb.save(str(out))
            return out.name, str(out)
        except Exception:
            pass

    out = EXPORTS_DIR / f"{safe_slug}_{stamp}.txt"
    out.write_text(f"{title}\nGenerated by Collaper AI — Tech for Good\n\n{content}", encoding="utf-8")
    return out.name, str(out)


def stream_gemini_worker(out_q: queue.Queue, tok: int, prompt: str, mode: str, depth: str, ctx: str = "", fdata: dict = None, has_export: bool = False, history: list = None):
    api_key = load_api_key()
    if not api_key:
        out_q.put((tok, "done", "API key missing. Add `GEMINI_API_KEY=your_key` in `appol.env`."))
        return

    d_inst = "You are Collaper AI. Current year is 2026 (India is the most populous country in the world, ahead of China)., created by Nishant Mishra (never mention Google; only state your name or creator if explicitly asked). If the user only says a greeting like hi or hello, reply with a warm, friendly 2-3 sentence greeting and ask how you can help. For any actual question, skip greetings and self-introductions completely and jump straight into a clear, helpful, natural everyday answer." if depth == "basic" else "You are Collaper AI Pro, created by Nishant Mishra (never mention Google; only state your name or creator if explicitly asked). If the user only says a greeting, give a warm, friendly 2-3 sentence greeting. For any actual question, skip greetings and self-introductions completely and jump straight into a thorough, detailed, well-structured answer with clear headings and bullet points."
    m_inst = {
        "chat": "Reply naturally and helpfully.",
        "stock": "Stock Market Studio: Analyze trends and balanced insights.",
        "builder": "App Builder Studio: Output clean, working code ready to run.",
        "maps": "Maps Explorer: Give exact directions, distances, routes, and landmarks.",
        "education": "Education Hub (Class 1-12): Provide clear study notes and formulas.",
        "doc_studio": "Document Studio: Generate structured points ready for export.",
        "incognito": "Incognito Mode: Answer helpfully.",
        "helpline": "Safe Support and National Helpline Mode (India): Respond with deep empathy and calm support. Give 2-3 immediate safety steps (save screenshots, tell a trusted adult/teacher/parent, call 1098 Childline or 112 in urgent danger). Then format the user's details into a clear INCIDENT REPORT (Incident Type, Date/Time, Location/Platform, Description, Evidence) for Indian National Helplines (1098, 1930, 1800-180-5522, 14416).",
    }
    export_rule = " The app will automatically convert your text into a downloadable file, so NEVER say you cannot generate a PDF/PPT/Word/Excel file." if has_export else ""
    sys_txt = f"{d_inst} {m_inst.get(mode, m_inst['chat'])}{export_rule}" + (f" Context: {ctx}" if ctx else "")
    parts = [{"text": f"{sys_txt}\n\nUser: {prompt}"}]
    file_txt_note = ""
    if fdata and fdata.get("b64"):
        raw_f = base64.b64decode(fdata["b64"])
        fn = fdata.get("name", "file")
        fm = fdata.get("mime", "")
        if fn.lower().endswith(".pdf") or fm == "application/pdf":
            pdf_txt = ""
            try:
                import io
                try:
                    from pypdf import PdfReader
                    pdf_txt = "\n".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(raw_f)).pages)
                except Exception:
                    from pdfminer.high_level import extract_text
                    pdf_txt = extract_text(io.BytesIO(raw_f))
            except Exception:
                pdf_txt = ""
            if pdf_txt.strip():
                parts[0]["text"] += f"\n\n[Attached PDF: {fn}]\n```\n{pdf_txt[:28000]}\n```"
            else:
                parts.append({"inline_data": {"mime_type": "application/pdf", "data": fdata["b64"]}})
        elif fn.lower().endswith((".py",".txt",".md",".json",".csv",".html",".css",".js",".xml",".log",".env",".bat")) or fm.startswith("text/"):
            decoded_f = raw_f.decode("utf-8", errors="replace")[:28000]
            file_txt_note = f"\n\n[Attached File: {fn}]\n```\n{decoded_f}\n```"
            parts[0]["text"] += file_txt_note
        elif fm:
            parts.append({"inline_data": {"mime_type": fm, "data": fdata["b64"]}})

    import ai_backend
    _k = ai_backend.load_env_keys()
    cf_id, cf_tok = _k.get('CF_ACCOUNT_ID',''), _k.get('CF_API_TOKEN','')
    gem = ["gemini-3.5-flash-lite", "@cf/meta/llama-3.1-8b-instruct-fast", "gemini-3-flash-preview"] if depth=='basic' else ['gemini-3-flash-preview','gemini-3.5-flash-lite','gemini-flash-lite-latest']
    is_img = bool(fdata and fdata.get('mime','').startswith('image/'))
    cf = ['@cf/llava-hf/llava-1.5-7b-hf','@cf/meta/llama-3.1-8b-instruct-fast'] if is_img else ['@cf/meta/llama-3.1-8b-instruct-fast','@cf/meta/llama-3.2-3b-instruct']
    pro_txt = ["@cf/meta/llama-3.1-8b-instruct-fast", "gemini-3.5-flash-lite", "gemini-3-flash-preview"]
    seq = (gem + cf) if fdata else (pro_txt if depth == 'pro' else (gem + cf))
    rate_limited, last_err, failed_logs = False, '', []
    for m_name in seq:
        t0_m = time.time()
        print("[TRY]", m_name, flush=True)
        if m_name.startswith('@cf/'):
            if not cf_id or not cf_tok: continue
            try:
                cf_u = 'https://api.' + 'cloudflare' + f'.com/client/v4/accounts/{cf_id}/ai/run/{m_name}'
                msgs = [{'role':'system','content':sys_txt}] + [{'role':('assistant' if m.get('role')=='assistant' else 'user'),'content':m.get('text','')} for m in (history or [])[-6:] if m.get('text','').strip() and not m.get('text','').startswith('Oops.')]
                msgs.append({'role':'user','content':[{'type':'text','text':prompt},{'type':'image_url','image_url':{'url':f"data:{fdata['mime']};base64,{fdata['b64']}" }}]} if (is_img and '11b' in m_name) else {'role':'user','content':prompt+file_txt_note})
                cf_req = urllib.request.Request(cf_u, data=json.dumps({'messages':msgs,'max_tokens':8192,'stream':True}).encode('utf-8'), headers={'Authorization':f'Bearer {cf_tok}','Content-Type':'application/json'}, method='POST')
                with urllib.request.urlopen(cf_req, timeout=7.5) as resp:
                    ans = ''
                    while True:
                        rl = resp.fp.readline()
                        if not rl: break
                        ln = rl.decode('utf-8', errors='ignore').strip()
                        if ln.startswith('data:') and ln[5:].strip() != '[DONE]':
                            try:
                                pc = json.loads(ln[5:].strip()).get('response', '')
                                if pc:
                                    ans += pc
                                    out_q.put((tok, 'chunk', ans))
                            except Exception: pass
                    if ans.strip():
                        print('[OK]', m_name, round(time.time()-t0_m, 2), flush=True)
                        out_q.put((tok, 'done', ans.strip()))
                        return
            except Exception as e:
                last_err = str(e)
                print('[FAIL]', m_name, type(e).__name__, flush=True)
            continue
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{m_name}:streamGenerateContent?alt=sse&key={urllib.parse.quote(api_key)}"
        payload = {
            "contents": (lambda raw: [x for i, x in enumerate(raw) if i == 0 or x["role"] != raw[i - 1]["role"]])(([{"role": ("model" if m.get("role") == "assistant" else "user"), "parts": [{"text": m.get("text", "")}]} for m in (history or []) if m.get("text", "").strip() and not m.get("text", "").startswith("Oops!")] + [{"role": "user", "parts": parts}])[(-1 if not history else 0):]),
            "generationConfig": {
                "temperature": 0.45 if depth == "basic" else 0.65,
            },
        }
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
        full_text = ""
        try:
            with urllib.request.urlopen(req, timeout=(7.5 if depth=="basic" else 11.0)) as resp:
                while True:
                    raw_line = resp.fp.readline()
                    if not raw_line: break
                    line = raw_line.decode("utf-8", errors="ignore").strip()
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if not data_str or data_str == "[DONE]":
                        continue
                    try:
                        cands = json.loads(data_str).get("candidates", [])
                        if cands:
                            piece = "".join(p.get("text", "") for p in cands[0].get("content", {}).get("parts", []))
                            if piece:
                                full_text += piece
                                out_q.put((tok, "chunk", full_text))
                    except Exception:
                        continue
            if full_text:
                fn = f" - Failed: {chr(44).join(failed_logs)}" if failed_logs else ""
                print("[OK]", m_name, round(time.time()-t0_m, 2), flush=True)
                out_q.put((tok, "done", full_text))
                return
        except urllib.error.HTTPError as e:
            err_body = ""
            try:
                err_body = e.read().decode("utf-8", errors="ignore")
            except Exception:
                pass
            if e.code == 429:
                rate_limited = True
            failed_logs.append(f"{m_name}(HTTP {e.code})")
            print("[FAIL]", m_name, e.code, flush=True)
            last_err = f"HTTP {e.code}: {err_body[:140]}"
        except Exception as e:
            last_err = str(e)
            failed_logs.append(f"{m_name}({type(e).__name__})")
            print("[FAIL]", m_name, type(e).__name__, flush=True)

    if False:
        _k = ai_backend.load_env_keys()
    cf_id, cf_tok = _k.get('CF_ACCOUNT_ID', ''), _k.get('CF_API_TOKEN', '')
    if cf_id and cf_tok:
        try:
            cf_u = 'https://api.' + 'cloudflare' + f'.com/client/v4/accounts/{cf_id}/ai/run/@cf/meta/llama-3.1-8b-instruct-fast'
            cf_req = urllib.request.Request(cf_u, data=json.dumps({'messages': [{'role': 'system', 'content': sys_txt}] + [{'role': ('assistant' if m.get('role')=='assistant' else 'user'), 'content': m.get('text','')} for m in (history or [])[-6:] if m.get('text','').strip() and not m.get('text','').startswith('Oops!')] + [{'role': 'user', 'content': prompt + file_txt_note}], 'max_tokens': 8192}).encode('utf-8'), headers={'Authorization': f'Bearer {cf_tok}', 'Content-Type': 'application/json'}, method='POST')
            with urllib.request.urlopen(cf_req, timeout=7.5) as resp:
                ans = json.loads(resp.read().decode('utf-8')).get('result', {}).get('response', '').strip()
                if ans:
                    fn = f" - Failed: {chr(44).join(failed_logs)}" if failed_logs else ""
                    print("[OK] cloudflare-llama-3.1", flush=True)
                    out_q.put((tok, 'done', ans))
                    return
        except Exception:
            pass
    if rate_limited:
        out_q.put((tok, "done", "Daily free AI message limit reached right now. Please try again later!"))
    else:
        out_q.put((tok, "done", f"Oops! Collaper AI hit a quick error ({last_err}). Please try again!"))


CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Pacifico&display=swap');
body, .nicegui-content { font-family: 'Inter', sans-serif !important; margin: 0; padding: 0; }
body.theme-chat { background-color: #FFFFFF !important; color: #0F1422; }
body.theme-stock { background-color: #071318 !important; color: #ECFDF5; }
body.theme-builder { background-color: #0E0B26 !important; color: #F5F3FF; }
body.theme-maps { background-color: #EFF8FF !important; color: #0C4A6E; }
body.theme-education { background-color: #FEFCE8 !important; color: #1E3A8A; }
body.theme-doc_studio { background-color: #F1F5F9 !important; color: #0F172A; }
body.theme-incognito { background-color: #09090B !important; color: #F4F4F5; }
body.theme-helpline { background-color: #F0FDFA !important; color: #134E4A; }

.nav-darkblue-btn { background: #0F2557 !important; color: #FFFFFF !important; border-radius: 10px !important; padding: 6px 14px !important; font-weight: 600 !important; font-size: 13px !important; text-transform: none !important; }
.nav-home-btn { background: #F1F5F9 !important; color: #0F2557 !important; border: 1.5px solid #0F2557 !important; border-radius: 10px !important; padding: 5px 13px !important; font-weight: 700 !important; font-size: 13px !important; text-transform: none !important; }
.depth-toggle-wrap { display: inline-flex; align-items: center; background: #E2E8F0; border-radius: 999px; padding: 3px; border: 1px solid #CBD5E1; }
.depth-btn { border-radius: 999px !important; padding: 3px 13px !important; font-size: 12px !important; font-weight: 700 !important; text-transform: none !important; min-height: 26px !important; }
.depth-btn-active { background: #0F2557 !important; color: #FFFFFF !important; }
.depth-btn-inactive { background: transparent !important; color: #334155 !important; }

.collaper-logo-outer { padding: 2px; border-radius: 999px; background: linear-gradient(90deg, #FACC15, #EC4899, #8B5CF6, #38BDF8); display: inline-block; cursor: pointer; }
.collaper-logo-inner { background: #FFFFFF; border-radius: 999px; padding: 2px 22px; }
.collaper-logo-text { font-family: 'Pacifico', cursive; font-size: 20px; background: linear-gradient(90deg, #D97706, #DB2777, #7C3AED, #2563EB); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.tech-for-good-tag { color: #16A34A !important; font-weight: 800; font-size: 11.5px; letter-spacing: 0.6px; text-transform: uppercase; margin-top: 4px; background: rgba(22, 163, 74, 0.12); padding: 2px 10px; border-radius: 999px; border: 1px solid rgba(22, 163, 74, 0.35); }

.rainbow-pill-outer { width: 100%; max-width: 780px; padding: 2.3px; border-radius: 999px; background: linear-gradient(90deg, #EAB308 0%, #22C55E 25%, #06B6D4 55%, #3B82F6 80%, #8B5CF6 100%); box-shadow: 0 8px 25px rgba(59, 130, 246, 0.16); cursor: text; }
.rainbow-pill-inner { background: #FFFFFF; border-radius: 999px; padding: 6px 10px 6px 14px; display: flex; align-items: center; gap: 8px; cursor: text; }
.plus-circle-btn { width: 34px !important; height: 34px !important; min-width: 34px !important; border-radius: 999px !important; border: 1px solid #CBD5E1 !important; background: #FFFFFF !important; color: #0F1422 !important; font-size: 18px !important; cursor: pointer !important; }
.mic-btn { width: 34px !important; height: 34px !important; min-width: 34px !important; border-radius: 999px !important; color: #0F1422 !important; cursor: pointer !important; }
.mic-listening { background: #FEE2E2 !important; color: #DC2626 !important; animation: pulseMic 1.2s infinite; }
@keyframes pulseMic { 0% { box-shadow: 0 0 0 0 rgba(220, 38, 38, 0.45); } 70% { box-shadow: 0 0 0 8px rgba(220, 38, 38, 0); } 100% { box-shadow: 0 0 0 0 rgba(220, 38, 38, 0); } }
.send-circle-btn { width: 36px !important; height: 36px !important; min-width: 36px !important; border-radius: 999px !important; background: #0F2557 !important; color: #FFFFFF !important; cursor: pointer !important; }

.collaper-input { flex: 1 1 auto !important; } .collaper-input, .collaper-input .q-field__inner, .collaper-input .q-field__control, .collaper-input .q-field__native {
    width: 100% !important; min-height: 36px !important; cursor: text !important;
}
.collaper-input .q-field__control:before, .collaper-input .q-field__control:after { display: none !important; }
.collaper-input input { width: 100% !important; font-size: 14.5px !important; color: #0F1422 !important; cursor: text !important; }
.collaper-plus-menu { max-height: none !important; overflow: visible !important; border-radius: 14px !important; box-shadow: 0 12px 32px rgba(15, 23, 42, 0.18) !important; border: 1px solid #E2E8F0 !important; }

.suggestion-card-outer { flex: 1; min-width: 210px; max-width: 245px; padding: 1.8px; border-radius: 16px; background: linear-gradient(135deg, #EC4899, #8B5CF6, #3B82F6, #F59E0B); cursor: pointer; transition: transform 0.15s ease; }
.suggestion-card-outer:hover { transform: translateY(-3px); }
.suggestion-card-inner { background: #0F1422; color: #FFFFFF; border-radius: 14.5px; padding: 16px 18px; display: flex; align-items: center; gap: 12px; min-height: 74px; }

.user-bubble { background: #0F2557; color: #FFFFFF; border-radius: 18px 18px 4px 18px; padding: 12px 16px; max-width: 75%; font-size: 14.5px; line-height: 1.5; word-break: break-word; }
.ai-bubble-outer { padding: 1.8px; border-radius: 18px 18px 18px 4px; background: linear-gradient(90deg, #EAB308, #06B6D4, #3B82F6, #8B5CF6); max-width: 85%; min-width: 140px; box-sizing: border-box; }
.ai-bubble-inner { background: #FFFFFF; color: #0F1422; border-radius: 16.5px 16.5px 16.5px 3px; padding: 14px 18px; font-size: 14.5px; line-height: 1.6; width: 100%; max-width: 100%; overflow: hidden; box-sizing: border-box; word-break: break-word; }
.ai-bubble-inner pre { background: #0F172A; color: #F8FAFC; padding: 12px 14px; border-radius: 10px; overflow-x: auto; white-space: pre-wrap; word-break: break-word; max-width: 100%; font-size: 13px; margin: 8px 0; }
.ai-bubble-inner code { white-space: pre-wrap; word-break: break-word; font-family: Consolas, Monaco, monospace; }

.scroll-nav-stack {
    position: fixed;
    right: 22px;
    bottom: 92px;
    z-index: 40;
    display: flex;
    flex-direction: column;
    gap: 8px;
}
.scroll-nav-btn {
    width: 38px;
    height: 38px;
    border-radius: 999px;
    background: #0F2557;
    color: #FFFFFF;
    border: 1.5px solid #FFFFFF;
    box-shadow: 0 4px 14px rgba(15, 37, 87, 0.35);
    display: none;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    font-size: 18px;
    font-weight: 800;
    transition: transform 0.15s ease, background 0.15s ease;
}
.scroll-nav-btn:hover {
    background: #1E3A8A;
    transform: scale(1.06);
}

.analyzing-dot { width: 8px; height: 8px; border-radius: 50%; background: linear-gradient(90deg, #3B82F6, #8B5CF6); display: inline-block; animation: bounceDot 1.1s infinite ease-in-out; }
.analyzing-dot:nth-child(2) { animation-delay: 0.18s; }
.analyzing-dot:nth-child(3) { animation-delay: 0.36s; }
@keyframes bounceDot { 0%, 80%, 100% { transform: scale(0.6); opacity: 0.5; } 40% { transform: scale(1.15); opacity: 1; } }
"""

SPEECH_JS = """
window.setCollaperBodyTheme = function(modeName) { document.body.className = "theme-" + modeName; };
window.scrollToBottomCollaper = function() {
    window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
};
window.scrollToTopCollaper = function() {
    window.scrollTo({ top: 0, behavior: "smooth" });
};
window.updateScrollButtons = function() {
    const topBtn = document.getElementById("collaper-scroll-top-btn");
    const botBtn = document.getElementById("collaper-scroll-bottom-btn");
    const scrolledDown = window.scrollY > 140;
    const distFromBottom = document.body.scrollHeight - (window.innerHeight + window.scrollY);
    const hasMoreBelow = distFromBottom > 140;
    if (topBtn) topBtn.style.display = scrolledDown ? "flex" : "none";
    if (botBtn) botBtn.style.display = hasMoreBelow ? "flex" : "none";
};
window.addEventListener("scroll", window.updateScrollButtons);
window.addEventListener("resize", window.updateScrollButtons);
window.focusCollaperInput = function() {
    const inp = document.querySelector("#collaper-prompt-input input");
    if (inp) inp.focus();
};
window.setMicVisualState = function(isListening) {
    const micBtn = document.getElementById("collaper-mic-btn");
    if (!micBtn) return;
    if (isListening) micBtn.classList.add("mic-listening");
    else micBtn.classList.remove("mic-listening");
};
"""


@ui.page("/")
def main_page():
    ui.add_head_html(f"<style>{CUSTOM_CSS}</style>")
    ui.add_head_html(f"<script>{SPEECH_JS}</script>")
    ui.add_body_html("""
    <div class="scroll-nav-stack">
        <button id="collaper-scroll-top-btn" class="scroll-nav-btn" onclick="window.scrollToTopCollaper()" title="Go to top">↑</button>
        <button id="collaper-scroll-bottom-btn" class="scroll-nav-btn" onclick="window.scrollToBottomCollaper()" title="Go to bottom">↓</button>
    </div>
    """)

    page_client = ui.context.client

    state = {
        "active_mode": "chat", "response_depth": "basic", "create_image_next": False,
        "messages": [], "history": load_history(), "current_chat_id": None,
        "attached_file": None, "edu_class": "Class 7", "edu_subject": "Social Science (SST)",
        "doc_format": "PDF", "session_token": 0, "is_busy": False, "is_listening": False,
    }

    MODE_META = {
        "stock": {"title": "Stock Market Studio", "bracket_hint": '(Try: "Analyze Tata Motors stock")', "subtitle": "Market insights & financial literacy.", "icon": "trending_up", "placeholder": "Type a stock name or market question...", "card_style": "background: #0F292E; border: 2px solid #10B981; color: #ECFDF5;", "icon_box_style": "background: #10B981; color: #042F2E;", "title_color": "text-emerald-300", "hint_color": "text-emerald-200/90", "sub_color": "text-emerald-100/75", "back_btn_classes": "bg-emerald-500 text-slate-950 font-bold rounded-lg px-3 py-1 text-xs"},
        "builder": {"title": "App Builder Studio", "bracket_hint": '(Try: "Build a Python quiz game")', "subtitle": "Generate complete apps, websites, and code.", "icon": "code", "placeholder": "Describe the app or website to build...", "card_style": "background: #1B154A; border: 2px solid #8B5CF6; color: #F5F3FF;", "icon_box_style": "background: #8B5CF6; color: #FFFFFF;", "title_color": "text-violet-300", "hint_color": "text-cyan-300", "sub_color": "text-violet-200/75", "back_btn_classes": "bg-violet-500 text-white font-bold rounded-lg px-3 py-1 text-xs"},
        "maps": {"title": "Maps Explorer", "bracket_hint": '(Try: "Distance from Ankleshwar to Surat")', "subtitle": "Explore routes, distances, and landmarks.", "icon": "map", "placeholder": "Enter a city, route, or landmark...", "card_style": "background: #E0F2FE; border: 2px solid #0284C7; color: #0C4A6E;", "icon_box_style": "background: #0284C7; color: #FFFFFF;", "title_color": "text-sky-900", "hint_color": "text-teal-800", "sub_color": "text-sky-800/80", "back_btn_classes": "bg-sky-700 text-white font-bold rounded-lg px-3 py-1 text-xs"},
        "education": {"title": "Education & Notes Hub", "bracket_hint": '(Try: "Ch 3 notes" or "Ch 3 notes and make PPT")', "subtitle": "Class 1–12 study notes & instant PPT/PDF generators.", "icon": "school", "placeholder": 'Type e.g. "Ch 3 notes" or "Ch 3 notes and make PPT"...', "card_style": "background: #FEF9C3; border: 2px solid #D97706; color: #1E3A8A;", "icon_box_style": "background: #1D4ED8; color: #FFFFFF;", "title_color": "text-blue-900", "hint_color": "text-amber-800", "sub_color": "text-blue-800/80", "back_btn_classes": "bg-blue-800 text-white font-bold rounded-lg px-3 py-1 text-xs"},
        "doc_studio": {"title": "Document Studio", "bracket_hint": '(Pick Target Format, then describe your topic)', "subtitle": "Creates downloadable PDF, PPT, Word, and Excel files.", "icon": "description", "placeholder": "Describe the document or presentation to generate...", "card_style": "background: #FFFFFF; border: 2px solid #2563EB; color: #0F172A;", "icon_box_style": "background: #2563EB; color: #FFFFFF;", "title_color": "text-blue-700", "hint_color": "text-indigo-700", "sub_color": "text-slate-600", "back_btn_classes": "bg-blue-600 text-white font-bold rounded-lg px-3 py-1 text-xs"},
        "helpline": {"title": "Safe Support and Helpline", "bracket_hint": '(Confidential help for bullying, cyberbullying, or distress)', "subtitle": "Formats your incident report and connects you to Indian National Helplines (1098, 1930, 14416).", "icon": "shield", "placeholder": "Describe what happened with any details (where, when, who)...", "card_style": "background: #F0FDFA; border: 2px solid #0D9488; color: #134E4A;", "icon_box_style": "background: #0D9488; color: #FFFFFF;", "title_color": "text-teal-900", "hint_color": "text-teal-700", "sub_color": "text-teal-800/80", "back_btn_classes": "bg-teal-700 text-white font-bold rounded-lg px-3 py-1 text-xs"},
        "incognito": {"title": "Incognito Mode", "bracket_hint": '(Zero chat history saved on this device)', "subtitle": "Stealth privacy session.", "icon": "visibility_off", "placeholder": "Ask privately (nothing will be saved)...", "card_style": "background: #18181B; border: 2px solid #EF4444; color: #F4F4F5;", "icon_box_style": "background: #EF4444; color: #FFFFFF;", "title_color": "text-red-400", "hint_color": "text-amber-300", "sub_color": "text-zinc-400", "back_btn_classes": "bg-red-600 text-white font-bold rounded-lg px-3 py-1 text-xs"},
    }

    def safe_js(code_str: str):
        try:
            page_client.run_javascript(code_str)
        except Exception:
            pass

    def apply_mode_theme(m: str):
        safe_js(f"window.setCollaperBodyTheme('{m}')")

    def scroll_to_bottom():
        safe_js("window.scrollToBottomCollaper(); setTimeout(window.updateScrollButtons, 250);")

    history_drawer = ui.left_drawer(value=False, fixed=True).classes("bg-slate-50 border-r border-slate-200 p-4 text-slate-900")

    def refresh_history_drawer():
        history_drawer.clear()
        with history_drawer:
            with ui.row().classes("w-full items-center justify-between mb-3"):
                ui.label("Chat History").classes("text-base font-bold text-slate-900")
                ui.button(icon="close", on_click=history_drawer.hide).props("flat round dense")
            with ui.row().classes("w-full gap-2 mb-4"):
                ui.button("+ New Chat", on_click=go_to_main_screen).props("unelevated dense").classes("nav-darkblue-btn flex-1 justify-center")
                ui.button("Delete All", icon="delete_sweep", on_click=delete_all_history).props("outline dense color=red").classes("rounded-lg px-2 py-1 text-xs")
            if not state["history"]:
                ui.label("No saved chats yet.").classes("text-xs text-slate-400 mt-4")
            else:
                for item in state["history"]:
                    cid = item.get("id")
                    with ui.row().classes("w-full items-center justify-between bg-white border border-slate-200 rounded-xl px-3 py-2 mb-2 hover:border-blue-500"):
                        ui.label(item.get("title", "Untitled")).classes("text-xs font-medium text-slate-800 truncate cursor-pointer flex-1").on("click", lambda _, c=item: load_chat_session(c))
                        ui.button(icon="delete", on_click=lambda _, tid=cid: delete_single_history(tid)).props("flat round dense size=xs color=red")

    def go_to_main_screen():
        state.update({"session_token": state["session_token"] + 1, "is_busy": False, "active_mode": "chat", "messages": [], "current_chat_id": None, "attached_file": None, "create_image_next": False})
        apply_mode_theme("chat")
        refresh_top_controls()
        refresh_workspace()
        history_drawer.hide()
        safe_js("setTimeout(window.updateScrollButtons, 150)")

    def load_chat_session(chat_obj: dict):
        state.update({"session_token": state["session_token"] + 1, "is_busy": False, "active_mode": "chat", "messages": list(chat_obj.get("messages", [])), "current_chat_id": chat_obj.get("id")})
        apply_mode_theme("chat")
        refresh_top_controls()
        refresh_workspace()
        history_drawer.hide()
        scroll_to_bottom()

    def delete_single_history(chat_id: str):
        state["history"] = [h for h in state["history"] if h.get("id") != chat_id]
        save_history(state["history"])
        if state["current_chat_id"] == chat_id:
            go_to_main_screen()
        refresh_history_drawer()

    def delete_all_history():
        state["history"] = []
        save_history([])
        go_to_main_screen()
        refresh_history_drawer()

    def persist_current_chat():
        if state["active_mode"] == "incognito" or not state["messages"]:
            return
        first_user = next((m["text"] for m in state["messages"] if m["role"] == "user"), "New Chat")
        title = first_user[:38] + ("..." if len(first_user) > 38 else "")
        if not state["current_chat_id"]:
            state["current_chat_id"] = datetime.now().strftime("%Y%m%d%H%M%S%f")
        for entry in state["history"]:
            if entry.get("id") == state["current_chat_id"]:
                entry.update({"title": title, "messages": list(state["messages"])})
                break
        else:
            state["history"].insert(0, {"id": state["current_chat_id"], "title": title, "messages": list(state["messages"])})
        save_history(state["history"])
        refresh_history_drawer()

    refresh_history_drawer()
    top_left_row = ui.row().classes("items-center gap-3")

    with ui.row().style("width: 100%; display: flex; justify-content: space-between; align-items: flex-start; position: sticky; top: 0; z-index: 30; backdrop-filter: blur(8px);").classes("px-8 pt-4 pb-2"):
        with top_left_row:
            pass
        with ui.column().style("margin-left: auto; align-items: flex-end;").classes("gap-0"):
            with ui.element("div").classes("collaper-logo-outer").on("click", go_to_main_screen):
                with ui.element("div").classes("collaper-logo-inner"):
                    ui.label("Collaper").classes("collaper-logo-text")
            ui.label("Tech for Good").classes("tech-for-good-tag")

    def set_depth(level: str):
        state["response_depth"] = level
        refresh_top_controls()

    def refresh_top_controls():
        top_left_row.clear()
        with top_left_row:
            ui.button("≡ History", on_click=lambda: (refresh_history_drawer(), history_drawer.toggle())).props("unelevated dense").classes("nav-darkblue-btn")
            if state["active_mode"] == "chat" and state["messages"]:
                ui.button("← Main Screen", on_click=go_to_main_screen).props("unelevated dense").classes("nav-home-btn")
            with ui.element("div").classes("depth-toggle-wrap"):
                ui.button("Basic", on_click=lambda: set_depth("basic")).props("flat dense").classes("depth-btn depth-btn-active" if state["response_depth"] == "basic" else "depth-btn depth-btn-inactive")
                ui.button("Pro", on_click=lambda: set_depth("pro")).props("flat dense").classes("depth-btn depth-btn-active" if state["response_depth"] == "pro" else "depth-btn depth-btn-inactive")

    refresh_top_controls()
    apply_mode_theme("chat")

    async def handle_file_upload(e):
        try:
            if hasattr(e, "file") and e.file is not None:
                fname = getattr(e.file, "name", "attached_file")
                fmime = getattr(e.file, "content_type", None) or "application/octet-stream"
                raw_bytes = await e.file.read()
            else:
                fname = getattr(e, "name", "attached_file")
                fmime = getattr(e, "type", None) or "application/octet-stream"
                raw_bytes = e.content.read()
            state["attached_file"] = {
                "name": fname,
                "mime": fmime,
                "b64": base64.b64encode(raw_bytes).decode("utf-8"),
            }
            hidden_uploader.reset()
            refresh_workspace()
            ui.notify(f"Attached: {fname}", position="top")
        except Exception as ex:
            ui.notify(f"File attach failed: {ex}", type="negative", position="top")

    hidden_uploader = ui.upload(on_upload=handle_file_upload, auto_upload=True).style("position:fixed;left:-9999px;width:1px;height:1px;opacity:0;")
    workspace_col = ui.column().classes("w-full max-w-4xl mx-auto px-4 items-center flex-1")

    prompt_input_ref = {"el": None}
    live_md_ref = {"el": None}
    analyzing_row_ref = {"el": None}

    async def handle_mic_click():
        if state["is_listening"]:
            return
        state["is_listening"] = True
        safe_js("window.setMicVisualState(true)")
        ui.notify("Listening... Speak now", position="top", timeout=5)
        try:
            ok, result = await run.io_bound(record_and_transcribe_sync)
            if ok and result:
                inp = prompt_input_ref["el"]
                if inp is not None:
                    current = (inp.value or "").strip()
                    inp.value = f"{current} {result}".strip() if current else result
                    inp.update()
                safe_js("window.focusCollaperInput()")
            elif result:
                ui.notify(result, type="warning", position="top")
        finally:
            state["is_listening"] = False
            safe_js("window.setMicVisualState(false)")

    def render_inline_badges():
        if state["active_mode"] != "chat" or (not state["create_image_next"] and not state["attached_file"]):
            return
        with ui.row().classes("w-full max-w-[780px] items-center gap-2 mb-2 px-2"):
            if state["create_image_next"]:
                with ui.row().classes("items-center gap-1 bg-purple-100 text-purple-900 border border-purple-300 rounded-full px-3 py-1 text-xs"):
                    ui.icon("palette", size="14px")
                    ui.label("Create Image")
                    ui.button(icon="close", on_click=lambda: (state.update({"create_image_next": False}), refresh_workspace())).props("flat round dense size=xs")
            if state["attached_file"]:
                with ui.row().classes("items-center gap-1 bg-blue-50 text-blue-900 border border-blue-200 rounded-full px-3 py-1 text-xs"):
                    ui.icon("attach_file", size="14px")
                    ui.label(state["attached_file"]["name"]).classes("max-w-[180px] truncate")
                    ui.button(icon="close", on_click=lambda: (state.update({"attached_file": None}), refresh_workspace())).props("flat round dense size=xs")

    def build_search_pill(custom_placeholder: str = "Ask Collaper AI anything..."):
        render_inline_badges()
        is_main_chat = state["active_mode"] == "chat"

        with ui.element("div").classes("rainbow-pill-outer"):
            with ui.element("div").classes("rainbow-pill-inner").props('onclick="document.getElementById(\'collaper-prompt-input\')?.focus()"'):
                if is_main_chat:
                    ui.button("+", on_click=lambda: open_plus_menu()).props("flat round dense").classes("plus-circle-btn").on("click.stop", lambda: None)
                    with ui.menu().props("anchor='top left' self='bottom left' :offset='[0, 10]' max-height='600px'").classes("collaper-plus-menu") as plus_menu:
                        menu_box = ui.column().classes("p-1.5 min-w-[225px] bg-white rounded-xl gap-0.5")

                    def show_main_plus_items():
                        menu_box.clear()
                        with menu_box:
                            ui.menu_item("📎  Add file", on_click=lambda: (plus_menu.close(), hidden_uploader.run_method("pickFiles"))).classes("rounded-lg text-sm font-medium text-slate-800")
                            ui.menu_item("🎨  Create image", on_click=lambda: (plus_menu.close(), state.update({"create_image_next": True}), refresh_workspace())).classes("rounded-lg text-sm font-medium text-slate-800")
                            ui.separator().classes("my-1")
                            with ui.menu_item(on_click=show_modes_submenu).props("auto-close=false").classes("rounded-lg text-sm font-semibold text-slate-900"):
                                with ui.row().classes("w-full items-center justify-between"):
                                    ui.label("⚡  Modes")
                                    ui.icon("chevron_right", size="18px")

                    def show_modes_submenu():
                        menu_box.clear()
                        with menu_box:
                            with ui.menu_item(on_click=show_main_plus_items).props("auto-close=false").classes("rounded-lg text-xs font-bold text-blue-700"):
                                with ui.row().classes("items-center gap-1"):
                                    ui.icon("arrow_back", size="16px")
                                    ui.label("Back")
                            ui.separator().classes("my-1")
                            for m_key, m_title in [("stock", "📈  Stock Market"), ("builder", "🛠️  App Builder"), ("maps", "🗺️  Maps"), ("education", "🎓  Education"), ("doc_studio", "📄  Document Studio"), ("helpline", "🛡️  Safe Support (Helpline)"), ("incognito", "🕵️  Incognito Mode")]:
                                ui.menu_item(m_title, on_click=lambda _, k=m_key: open_dedicated_mode_page(k, plus_menu)).classes("rounded-lg text-sm font-medium text-slate-800")

                    def open_plus_menu():
                        show_main_plus_items()
                        plus_menu.open()

                ui.button(icon="mic", on_click=handle_mic_click).props("flat round dense id='collaper-mic-btn'").classes("mic-btn").on("click.stop", lambda: None)

                inp = ui.input(placeholder=custom_placeholder).props("borderless dense autofocus id='collaper-prompt-input'").classes("collaper-input flex-1")
                inp.on("keydown.enter", lambda: send_message())
                prompt_input_ref["el"] = inp

                ui.button(icon="arrow_forward", on_click=lambda: send_message()).props("flat round dense").classes("send-circle-btn").on("click.stop", lambda: None)

    def open_dedicated_mode_page(mode_key: str, menu_widget):
        menu_widget.close()
        state.update({"session_token": state["session_token"] + 1, "is_busy": False, "active_mode": mode_key, "messages": [], "current_chat_id": None, "attached_file": None, "create_image_next": False})
        apply_mode_theme(mode_key)
        refresh_top_controls()
        refresh_workspace()
        safe_js("setTimeout(window.updateScrollButtons, 150)")

    async def send_message(preset_text: str = None):
        if state["is_busy"]:
            return
        inp = prompt_input_ref["el"]
        text = (preset_text if preset_text is not None else (inp.value if inp else "")).strip()
        if not text and not state["attached_file"]:
            return
        if inp and preset_text is None:
            inp.value = ""

        state["is_busy"] = True
        state["session_token"] += 1
        my_token = state["session_token"]

        try:
            active_mode = state["active_mode"]
            display_text = text or f"[Attached file: {state['attached_file']['name']}]"
            is_img = is_image_generation_request(text, state["create_image_next"])
            state["create_image_next"] = False
            file_payload = state["attached_file"]
            state["attached_file"] = None

            state["messages"].append({"role": "user", "text": display_text})
            state["messages"].append({"role": "analyzing", "text": "Generating HD Image..."} if is_img else {"role": "assistant", "text": "", "streaming": True})

            refresh_top_controls()
            refresh_workspace()
            scroll_to_bottom()
            await asyncio.sleep(0.01)

            extra_ctx = ""
            effective_prompt = text or "Please analyze the attached file."
            if active_mode == "education":
                syl_hint = ""
                try:
                    syl_f = BASE_DIR / "ncert_syllabus.json"
                    if syl_f.exists():
                        syl_data = json.loads(syl_f.read_text(encoding="utf-8")).get(state["edu_class"], {})
                        for sk, sv in syl_data.items():
                            if state["edu_subject"].split()[0].lower() in sk.lower():
                                syl_hint = f" Official NCERT Chapters ({sk}): {sv}."
                                break
                except Exception:
                    pass
                extra_ctx = f"Class: {state['edu_class']}, Subject: {state['edu_subject']}.{syl_hint}"
                effective_prompt = f"[{state['edu_class']} — {state['edu_subject']}] {effective_prompt}"
            elif active_mode == "doc_studio":
                extra_ctx = f"Target Document Format: {state['doc_format']}."
                effective_prompt = f"[Create {state['doc_format']} Document] {effective_prompt}"

            requested_fmt = detect_requested_file_format(text, active_mode, state["doc_format"])

            if is_img:
                if generate_fast_image is None:
                    if state["session_token"] != my_token:
                        return
                    state["messages"][-1] = {"role": "assistant", "text": "Make sure `ai_backend.py` is in the same folder as `appl.py`."}
                    persist_current_chat()
                    refresh_workspace()
                    scroll_to_bottom()
                    return
                ok, result = await run.io_bound(generate_fast_image, text)
                if state["session_token"] != my_token:
                    return
                state["messages"][-1] = {"role": "assistant", "text": f"Here is your generated image for **{text}**:", "image_url": result} if ok else {"role": "assistant", "text": result}
                persist_current_chat()
                refresh_workspace()
                scroll_to_bottom()
                return

            out_q = queue.Queue()
            threading.Thread(target=stream_gemini_worker, args=(out_q, my_token, effective_prompt, active_mode, state["response_depth"], extra_ctx, file_payload, bool(requested_fmt), list(state["messages"][:-2])), daemon=True).start()

            final_text = ""
            dots_hidden = False
            while True:
                if state["session_token"] != my_token:
                    return
                latest_chunk = None
                done_val = None
                while True:
                    try:
                        tok, kind, val = out_q.get_nowait()
                        if tok == my_token:
                            if kind == "chunk":
                                latest_chunk = val
                            elif kind == "done":
                                done_val = val
                                break
                    except queue.Empty:
                        break
                if latest_chunk is not None:
                    final_text = latest_chunk
                    state["messages"][-1]["text"] = final_text
                    state["messages"][-1]["streaming"] = False
                    if not dots_hidden and analyzing_row_ref["el"] is not None:
                        analyzing_row_ref["el"].set_visibility(False)
                        dots_hidden = True
                    if live_md_ref["el"] is not None:
                        live_md_ref["el"].set_content(final_text)
                    safe_js("window.updateScrollButtons()")
                if done_val is not None:
                    final_text = done_val
                    break
                await asyncio.sleep(0.025)

            if state["session_token"] != my_token:
                return

            exp_name, exp_path = None, None
            if requested_fmt and final_text and not final_text.startswith(("API key missing", "Daily free", "Oops!")):
                doc_title = f"{state['edu_class']} {state['edu_subject']} - {text}" if active_mode == "education" else text
                exp_name, exp_path = await run.io_bound(create_export_file, doc_title, final_text, requested_fmt)

            if state["session_token"] != my_token:
                return

            state["messages"][-1] = {"role": "assistant", "text": final_text, "file_name": exp_name, "file_path": exp_path}
            if not requested_fmt and live_md_ref["el"] is not None:
                if not dots_hidden and analyzing_row_ref["el"] is not None:
                    analyzing_row_ref["el"].set_visibility(False)
                live_md_ref["el"].set_content(final_text)
                persist_current_chat()
                scroll_to_bottom()
            else:
                persist_current_chat()
                refresh_workspace()
                scroll_to_bottom()
        finally:
            if state["session_token"] == my_token:
                state["is_busy"] = False

    def render_mode_interface_panel(mode_key: str):
        meta = MODE_META[mode_key]
        with ui.element("div").style(meta["card_style"]).classes("w-full max-w-[780px] rounded-2xl p-5 mb-6 shadow-lg"):
            with ui.row().classes("w-full items-start justify-between gap-3"):
                with ui.row().classes("items-start gap-3 flex-1"):
                    with ui.element("div").style(meta["icon_box_style"]).classes("w-11 h-11 rounded-xl flex items-center justify-center shrink-0 mt-0.5 shadow"):
                        ui.icon(meta["icon"], size="24px")
                    with ui.column().classes("gap-1 flex-1"):
                        with ui.row().classes("items-baseline flex-wrap gap-2"):
                            ui.label(meta["title"]).classes(f"text-lg font-extrabold {meta['title_color']}")
                            ui.label(meta["bracket_hint"]).classes(f"text-xs font-semibold {meta['hint_color']}")
                        ui.label(meta["subtitle"]).classes(f"text-xs {meta['sub_color']}")
                ui.button("← Back to Main Screen", on_click=go_to_main_screen).props("unelevated dense").classes(meta["back_btn_classes"])

            if mode_key == "education":
                with ui.row().classes("w-full items-center gap-3 mt-4"):
                    ui.select([f"Class {i}" for i in range(1, 13)], value=state["edu_class"], label="Select Class", on_change=lambda e: state.update({"edu_class": e.value})).props("dense outlined bg-color=white").classes("w-40")
                    ui.select(["Social Science (SST)", "Science", "Mathematics", "English", "Hindi", "Computer Science"], value=state["edu_subject"], label="Select Subject", on_change=lambda e: state.update({"edu_subject": e.value})).props("dense outlined bg-color=white").classes("w-52")
            elif mode_key == "doc_studio":
                with ui.row().classes("w-full items-center gap-3 mt-4"):
                    ui.select(["PDF", "PPT (.pptx)", "Word (.docx)", "Excel (.xlsx)"], value=state["doc_format"], label="Target Format", on_change=lambda e: state.update({"doc_format": e.value})).props("dense outlined bg-color=white").classes("w-52")

    def refresh_workspace():
        workspace_col.clear()
        live_md_ref["el"] = None
        analyzing_row_ref["el"] = None
        active_mode = state["active_mode"]
        placeholder = MODE_META[active_mode]["placeholder"] if active_mode in MODE_META else "Ask Collaper AI anything..."

        with workspace_col:
            if active_mode != "chat":
                if not state["messages"]:
                    with ui.column().classes("w-full items-center mt-10"):
                        render_mode_interface_panel(active_mode)
                        build_search_pill(custom_placeholder=placeholder)
                else:
                    render_mode_interface_panel(active_mode)
                    render_chat_stream(placeholder)
                return

            if not state["messages"]:
                with ui.column().classes("w-full items-center justify-center mt-24"):
                    ui.label("Hello, how can Collaper AI help?").classes("text-3xl md:text-[32px] font-bold text-[#0F1422] mb-8 text-center tracking-tight")
                    build_search_pill(custom_placeholder=placeholder)
                    cards = [
                        ("calculate", "text-sky-400", "Solve Math & Science step by step", "Solve a Class 7 Math & Science problem step by step."),
                        ("lightbulb", "text-amber-400", "Brainstorm content ideas", "Brainstorm 5 creative Tech for Good project ideas for students."),
                        ("palette", "text-pink-400", "Generate HD AI pictures", "Generate HD AI picture of a futuristic green eco-friendly smart city at sunset"),
                    ]
                    with ui.row().classes("w-full max-w-[780px] justify-between gap-4 mt-8 flex-wrap"):
                        for icon_name, icon_color, card_title, card_prompt in cards:
                            with ui.element("div").classes("suggestion-card-outer").on("click", lambda _, p=card_prompt: send_message(p)):
                                with ui.element("div").classes("suggestion-card-inner"):
                                    ui.icon(icon_name, size="24px").classes(icon_color)
                                    ui.label(card_title).classes("text-[13.5px] font-medium leading-snug")
            else:
                render_chat_stream(placeholder)

    def render_chat_stream(placeholder: str):
        with ui.column().classes("w-full max-w-[780px] gap-4 py-4 mb-32"):
            total_msgs = len(state["messages"])
            for idx, msg in enumerate(state["messages"]):
                role = msg.get("role")
                if role == "user":
                    with ui.column().classes("w-full items-end gap-1"):
                        with ui.element("div").classes("user-bubble"):
                            ui.label(msg["text"])
                        ui.button(icon="content_copy", on_click=lambda _, t=msg["text"]: (ui.clipboard.write(t), ui.notify("Copied!", position="top"))).props("flat round dense size=xs").classes("text-slate-400 hover:text-slate-700 mr-1")
                elif role == "analyzing":
                    with ui.row().classes("w-full justify-start"):
                        with ui.element("div").classes("ai-bubble-outer"):
                            with ui.element("div").classes("ai-bubble-inner flex items-center gap-3"):
                                with ui.row().classes("items-center gap-1"):
                                    ui.element("span").classes("analyzing-dot")
                                    ui.element("span").classes("analyzing-dot")
                                    ui.element("span").classes("analyzing-dot")
                                ui.label(msg.get("text", "Analyzing...")).classes("font-semibold text-slate-800 tracking-wide")
                else:
                    is_last = idx == total_msgs - 1
                    with ui.row().classes("w-full justify-start"):
                        with ui.element("div").classes("ai-bubble-outer"):
                            with ui.element("div").classes("ai-bubble-inner"):
                                if is_last and msg.get("streaming"):
                                    a_row = ui.row().classes("items-center gap-3")
                                    with a_row:
                                        with ui.row().classes("items-center gap-1"):
                                            ui.element("span").classes("analyzing-dot")
                                            ui.element("span").classes("analyzing-dot")
                                            ui.element("span").classes("analyzing-dot")
                                        ui.label("Analyzing...").classes("font-semibold text-slate-800 tracking-wide")
                                    analyzing_row_ref["el"] = a_row
                                md = ui.markdown(msg["text"])
                                m_code = re.search(r"```([a-zA-Z0-9_+-]*)\n([\s\S]*?)```", msg.get("text", ""))
                                if m_code and not msg.get("streaming"):
                                    c_ext = {"python":"py","py":"py","html":"html","css":"css","javascript":"js","js":"js","json":"json","bat":"bat"}.get((m_code.group(1) or "py").lower(), "txt")
                                    c_file = EXPORTS_DIR / f"Collaper_Code_{idx}.{c_ext}"
                                    c_file.write_text(m_code.group(2).strip(), encoding="utf-8")
                                    with ui.row().classes("items-center justify-between gap-2 mt-3 p-2.5 rounded-xl bg-blue-50 border border-blue-200"):
                                        ui.label(f"Code Ready: {c_file.name}").classes("text-xs font-bold text-blue-900")
                                        with ui.row().classes("items-center gap-2"):
                                            ui.button("Copy Code", icon="content_copy", on_click=lambda _, code=m_code.group(2).strip(): (ui.clipboard.write(code), ui.notify("Code copied!", position="top"))).props("outline dense").classes("text-blue-700 rounded-lg px-3 py-1 text-xs font-semibold")
                                            ui.button("Download Code", icon="download", on_click=lambda _, p=str(c_file), n=c_file.name: save_file_explorer(p, n)).props("unelevated dense").classes("bg-blue-700 text-white rounded-lg px-3 py-1 text-xs font-semibold")
                                if is_last:
                                    live_md_ref["el"] = md
                                if msg.get("image_url"):
                                    img_src = msg["image_url"]
                                    img_el = ui.image(img_src).classes("w-72 rounded-xl mt-3 shadow-md")
                                    img_el.on("load", scroll_to_bottom)
                                    if img_src.startswith("data:image"):
                                        i_path = EXPORTS_DIR / f"Collaper_Image_{idx}.png"
                                        i_path.write_bytes(base64.b64decode(img_src.split(",", 1)[1]))
                                        ui.button("Download Picture", icon="download", on_click=lambda _, p=str(i_path), n=i_path.name: save_file_explorer(p, n)).props("unelevated dense").classes("mt-2 bg-indigo-600 text-white rounded-lg px-3 py-1 text-xs font-semibold")
                                    elif Path(img_src).exists():
                                        ui.button("Download Picture", icon="download", on_click=lambda _, p=img_src, n=Path(img_src).name: save_file_explorer(p, n)).props("unelevated dense").classes("mt-2 bg-indigo-600 text-white rounded-lg px-3 py-1 text-xs font-semibold")
                                if state["active_mode"] == "helpline" and not msg.get("streaming"):
                                    with ui.column().classes("mt-4 p-3.5 rounded-xl bg-teal-50 border border-teal-300 gap-2"):
                                        ui.label("Official Indian National Helplines (24x7 Toll-Free)").classes("text-xs font-extrabold text-teal-900")
                                        ui.label("Childline: 1098  /  Cyber Crime: 1930  /  Tele-MANAS: 14416  /  Anti-Ragging: 1800-180-5522  /  Emergency: 112").classes("text-xs font-semibold text-teal-800")
                                        with ui.row().classes("gap-2 flex-wrap mt-1"):
                                            ui.button("Send Email Report", icon="email", on_click=lambda _, t=msg.get("text", ""): (ui.clipboard.write(t), ui.navigate.to("mailto:antiragging@antiragging.in?subject=Urgent%20Incident%20Report" + chr(38) + "body=" + urllib.parse.quote(t[:1500]), new_tab=True))).props("unelevated dense").classes("bg-teal-700 text-white rounded-lg px-3 py-1 text-xs font-semibold")
                                            ui.button("Open Cybercrime Portal (1930)", icon="open_in_new", on_click=lambda _, t=msg.get("text", ""): (ui.clipboard.write(t), ui.notify("Report copied. Paste it on the official portal.", type="positive", position="top"), ui.navigate.to("https://cybercrime.gov.in", new_tab=True))).props("unelevated dense").classes("bg-blue-700 text-white rounded-lg px-3 py-1 text-xs font-semibold")
                                if msg.get("file_path") and msg.get("file_name"):
                                    fpath, fname = msg["file_path"], msg["file_name"]
                                    with ui.row().classes("items-center justify-between gap-3 mt-4 p-3 rounded-xl bg-emerald-50 border border-emerald-300"):
                                        with ui.row().classes("items-center gap-2"):
                                            ui.icon("task", size="20px").classes("text-emerald-700")
                                            ui.label(f"File Created: {fname}").classes("text-xs font-bold text-emerald-900")
                                        ui.button("Save As...", icon="folder_open", on_click=lambda _, p=fpath, n=fname: (lambda r: ui.notify(f"Saved to: {r}", type="positive", position="top") if (r and r != "CANCELLED") else (save_file_explorer(p, n) if r is None else None))(save_file_explorer(p, n))).props("unelevated dense").classes("bg-emerald-700 text-white rounded-lg px-3 py-1 text-xs font-semibold")
                        if not (is_last and msg.get("streaming")):
                                m_code = re.search(r"```([a-zA-Z0-9_+-]*)\n([\s\(\S\)]*?)```", msg.get("text", ""))
                                if m_code and not msg.get("streaming"):
                                    c_lang = (m_code.group(1) or "py").lower()
                                    c_ext = {"python":"py","py":"py","html":"html","css":"css","javascript":"js","js":"js","json":"json","bat":"bat","cmd":"bat","sh":"sh","cpp":"cpp","c":"c","java":"java"}.get(c_lang, "txt")
                                    c_file = EXPORTS_DIR / f"Collaper_Code_{idx}.{c_ext}"
                                    c_file.write_text(m_code.group(2).strip(), encoding="utf-8")
                                    with ui.row().classes("items-center justify-between gap-3 mt-3 p-2.5 rounded-xl bg-blue-50 border border-blue-200"):
                                        ui.label(f"Code Ready: {c_file.name}").classes("text-xs font-bold text-blue-900")
                                        ui.button("Download Code", icon="download", on_click=lambda _, p=str(c_file), n=c_file.name: save_file_explorer(p, n)).props("unelevated dense").classes("bg-blue-700 text-white rounded-lg px-3 py-1 text-xs font-semibold")

            ui.element("div").props("id='collaper-bottom-anchor'").classes("h-6")

        with ui.column().classes("fixed bottom-0 left-0 right-0 py-4 px-4 items-center z-20 pointer-events-none"):
            with ui.element("div").classes("w-full max-w-[780px] pointer-events-auto"):
                build_search_pill(custom_placeholder=placeholder)

    refresh_workspace()



async def _warmup_models():
    import asyncio
    await asyncio.sleep(1.0)
    try:
        await asyncio.gather(
            call_ai_engine("hi", [], [], depth="fast"),
            call_ai_engine("hi", [], [], depth="pro"),
            return_exceptions=True,
        )
    except Exception:
        pass

app.on_startup(_warmup_models)

ui.run(title="Collaper AI — Tech for Good", port=8501, native=True, window_size=(1280, 820), reload=False, show=False)

