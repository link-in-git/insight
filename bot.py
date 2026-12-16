import requests
import time
import random
import os
import sys
import base64
import io
import json
import re
import textwrap
import unicodedata
from PIL import Image, ImageDraw, ImageFont

# ================= НАСТРОЙКИ =================
TG_TOKEN = os.getenv("TG_TOKEN", "")
TG_CHANNEL = os.getenv("TG_CHANNEL", "")
TG_CHANNEL_URL = os.getenv("TG_CHANNEL_URL", "")
VK_TOKEN = os.getenv("VK_TOKEN", "")
VK_GROUP_TOKEN = os.getenv("VK_GROUP_TOKEN", "")
VK_GROUP_ID = os.getenv("VK_GROUP_ID", "")
VK_GROUP_URL = os.getenv("VK_GROUP_URL", "")
VK_API_VERSION = "5.199"
CF_ACCOUNT_ID = os.getenv("CF_ACCOUNT_ID", "")
CF_API_TOKEN = os.getenv("CF_API_TOKEN", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_PROXY = os.getenv("GEMINI_PROXY", "")
GEMINI_MODELS = ["gemini-flash-latest", "gemini-flash-lite-latest", "gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]
GEMINI_IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")
IMAGE_ENGINE = os.getenv("IMAGE_ENGINE", "gemini")
USED_TOPICS_FILE = os.getenv("USED_TOPICS_FILE", "used_topics.json")
MAX_USED_TOPICS = 1000

GARBLE_RE = re.compile(r"[\u0300-\u036f\u1d00-\ud7ff\u200b-\u200f\ufeff\u00ad\u2060]")
LINE_SEPS = ("\u2028", "\u2029", "\u000b", "\u000c")
HYPHEN_VARIANTS = ("\u2010", "\u2011", "\u2012", "\u2013", "\u2014", "\u2015",
                   "\ufe58", "\ufe63", "\uff0d", "\u00ad")

EMOJI_CHARS = (
    r"\U0001F000-\U0001FAFF"
    r"\u2600-\u27BF"
    r"\u2B00-\u2BFF"
)

SPARKS = [
    "память и воспоминания", "сон и сновидения", "внимание и фокус", "прокрастинация",
    "эмоции и тревога", "привычки и рутина", "мотивация и цели", "усталость и восстановление",
    "самовосприятие и самооценка", "отношения и границы", "мышление и решения", "скука и паузы",
]

PROMPT = """
Ты — автор канала «Инсайт дня». Коротко, тепло, по делу, без воды.
ШАГ 1: выбери тему САМ: психология повседневности, работа мозга, привычки, эмоции, сон, память,
внимание, прокрастинация, отношения с собой. Только проверенные механизмы; НЕ выдумывай исследования,
имена, вузы, точные годы и цифры. НЕ преувеличивай.
ШАГ 2: ПОСТ.
1. Хук-вопрос или парадокс (до 15 слов), отдельная строка.
2. Тело 300-500 симв: 2-3 абзаца через пустую строку, эмодзи в начале абзаца; объясни механизм просто и правильно.
3. Практический вывод-совет (1-2 предложения).
4. Отдельная строка: '📌 Сохрани, чтобы не потерять.'
5. Вопрос читателю в конце (отдельная строка).
ТЕКСТ: чистый русский, обычные слова, БЕЗ спецсимволов и невидимых знаков.
ЗАПРЕЩЕНЫ слова с дефисом (из-за, когда-нибудь, что-то, по-прежнему): заменяй синонимами без дефиса
(по причине, однажды, нечто, всё ещё). Внутри абзаца НЕ делай переносов строк; абзацы разделяй пустой строкой.
ЗАГОЛОВОК до 40 символов, без опечаток и транслитераций.
ПРОМПТ на АНГЛИЙСКОМ: сюрреалистичная метафора темы маслом; начни с
'Surreal metaphor oil painting, visible brushstrokes, palette knife texture,' затем до 25 слов; БЕЗ текста и букв.
Формат строго (без markdown, без звёздочек и решёток):
ТЕМА: [5-10 слов]
ЗАГОЛОВОК: [...]
ТЕКСТ: [хук + тело + вывод + 📌 + вопрос]
ПРОМПТ: [англ. сцена маслом]
"""

FALLBACK_PROMPT = """
Напиши короткий пост для канала «Инсайт дня» про один проверенный психологический механизм повседневности.
Без выдуманных исследований, имён, годов и цифр. Без слов с дефисом. Без переносов строк внутри абзаца.
Структура: хук-вопрос; 2 абзаца через пустую строку с эмодзи в начале; совет; строка '📌 Сохрани, чтобы не потерять.'; вопрос читателю.
ЗАГОЛОВОК до 40 символов. ПРОМПТ англ. до 25 слов, начни с 'Surreal metaphor oil painting, visible brushstrokes, palette knife texture,'; без текста.
Формат строго:
ТЕМА: [...]
ЗАГОЛОВОК: [...]
ТЕКСТ: [...]
ПРОМПТ: [...]
"""

PROOFREAD_PROMPT = """
Ты — корректор. Заголовок: {headline}
Исправь ВСЕ опечатки; каждое слово — реальное русское слово в правильной форме.
Сохрани смысл и длину до 40 символов. Если ошибок нет — верни без изменений.
Верни ТОЛЬКО одну строку заголовка.
"""

STYLE_PREFIX = "Surreal metaphor oil painting, visible brushstrokes, palette knife texture, dreamlike composition. "
OIL_SUFFIX = (
    ", traditional oil painting on canvas, visible brushstrokes and palette knife texture, "
    "impasto paint ridges catching light, linen canvas showing through, painterly not photographic, "
    "any color palette (free choice of colors), "
    "no smooth surfaces, no flat shading, no vector, no airbrush, no photorealism, no 3d, "
    "no artifacts, no deformed anatomy, no text, no letters, no watermark"
)


# =====================================================
# 0. САНИТАР + ФОРМАТИРОВАНИЕ
# =====================================================
def _fix_tofu_emoji(s):
    """Убирает/заменяет эмодзи Unicode 13+, которые ВК рисует как ▯ (например, 🪞)."""
    repl = {
        "🪞": "🖼️",
        "🪟": "🖼️",
        "🪨": "🪨",
        "🫀": "❤️",
        "🫁": "💨",
        "🫂": "🤗",
        "🫧": "💭",
        "🫠": "😅",
        "🫣": "🙈",
        "🫤": "😕",
        "🫥": "😶",
        "🫨": "😵",
    }
    for k, v in repl.items():
        s = s.replace(k, v)
    # Остальные редкие эмодзи из блока 1FA70–1FAFF заменяем на безопасные/убираем
    s = re.sub(r"[\U0001FA70-\U0001FAFF]", "", s)
    s = s.replace("\ufe0f", "")
    return s


def _clean(s):
    s = _fix_tofu_emoji(s or "")
    s = s.replace("**", "").replace("*", "").replace("#", "").replace("`", "")
    for ls in LINE_SEPS:
        if ls:
            s = s.replace(ls, "\n")
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    for h in HYPHEN_VARIANTS:
        if h:
            s = s.replace(h, "-")
    s = unicodedata.normalize("NFKC", s)
    s = "".join(ch for ch in s
                if unicodedata.category(ch) not in ("Mn", "Cf", "Co")
                and not (0x1D00 <= ord(ch) <= 0x1D7F))
    return "\n".join(ln.strip() for ln in s.split("\n")).strip()


def format_post(text):
    text = _fix_tofu_emoji(text or "")
    for ls in LINE_SEPS:
        if ls:
            text = text.replace(ls, "\n")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    for h in HYPHEN_VARIANTS:
        if h:
            text = text.replace(h, "-")

    # 1. Статус 🔒/🔓 всегда отдельным абзацем
    text = re.sub(r"[ \t]*(🔒|🔓)[ \t]*", r"\n\n\1 ", text)

    # 2. Сшиваем реальные дефисные разрывы через любые переносы
    text = re.sub(r"([а-яёa-z,;:])-\s*\n+\s*([а-яёa-z])", r"\1-\2", text, flags=re.I)
    text = re.sub(r"([а-яёa-z,;:])\s*\n+\s*-([а-яёa-z])", r"\1-\2", text, flags=re.I)

    # 3. Любой эмодзи (включая ⚡, ❌, ✅, 💡) в середине текста -> с нового абзаца
    text = re.sub(rf"(?<=[.!?…])\s+([{EMOJI_CHARS}])", r"\n\n\1", text)
    text = re.sub(rf"[ \t]+([{EMOJI_CHARS}])", r"\n\n\1", text)
    text = re.sub(rf"(?<!\n)([{EMOJI_CHARS}])", r"\n\n\1", text)

    # 4. Разбиваем по строкам (Gemini часто ставит одиночный \n вместо \n\n)
    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    blocks = []
    for ln in lines:
        if not blocks:
            blocks.append(ln)
            continue

        prev = blocks[-1]
        # Эмодзи/статус в начале строки — всегда новый абзац
        if re.match(rf"^([{EMOJI_CHARS}]|🔒|🔓)", ln):
            blocks.append(ln)
        # Если предыдущий блок — 📌 или ❌/✅ Сохрани, то вопрос идёт с новой строки без пустой
        elif prev.startswith("📌") or re.match(r"^(?:❌|✅)\s*Сохрани", prev):
            blocks.append(ln)
        # Склеиваем только явный обрыв середины предложения (строчная буква и нет точки в конце prev)
        elif ln[:1].islower() and not prev.endswith((".", "!", "?", "…", ":")):
            blocks[-1] = prev + " " + ln
        elif ln.startswith("-"):
            blocks[-1] = prev + ln
        else:
            blocks.append(ln)

    text = "\n\n".join(blocks)

    # 5. Если 📌/❌ Сохрани склеились с вопросом в одну строку — разносим по строкам
    text = re.sub(r"((?:📌|❌|✅)\s*Сохрани[^\n]*?[.!])\s+(?=[А-ЯЁA-Z])", r"\1\n", text)
    # 📌 + вопрос всегда с одинарным переносом (без пустой строки)
    text = re.sub(r"(📌[^\n]+)\n\n+", r"\1\n", text)
    text = re.sub(r"((?:❌|✅)\s*Сохрани[^\n]+)\n\n+", r"\1\n", text)

    # 6. Внутрисловные дефисы -> неразрывный U+2011
    text = re.sub(r"(?<=[а-яёa-z])-(?=[а-яёa-z])", "\u2011", text, flags=re.I)

    # 7. Нормализуем лишние переносы
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


def final_text(t):
    """Минимальная страховка перед отправкой в ВК/ТГ."""
    t = t or ""
    for ls in LINE_SEPS:
        if ls:
            t = t.replace(ls, "\n")
    t = t.replace("\r\n", "\n").replace("\r", "\n")
    t = re.sub(r"([а-яёa-z,;:])\s*\n+\s*-\s*([а-яёa-z])", r"\1-\2", t, flags=re.I)
    t = re.sub(r"([а-яёa-z,;:])-\s*\n+\s*([а-яёa-z])", r"\1-\2", t, flags=re.I)
    t = re.sub(r"(?<=[а-яёa-z])-(?=[а-яёa-z])", "\u2011", t, flags=re.I)
    return t


# =====================================================
# 1. ИСТОРИЯ + ДЕДУП
# =====================================================
def _stem_tokens(s):
    return {w[:6] for w in re.findall(r"[а-яё]{4,}", (s or "").lower())}

def _fp_of(theme, headline, text=""):
    return sorted(_stem_tokens(f"{theme} {headline}"))

def load_history():
    if os.path.exists(USED_TOPICS_FILE):
        try:
            with open(USED_TOPICS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            out = []
            if isinstance(data, list):
                for d in data:
                    if isinstance(d, dict):
                        if not d.get("fp"):
                            d["fp"] = _fp_of(d.get("theme", ""), d.get("headline", ""))
                        out.append(d)
                    elif isinstance(d, str):
                        out.append({"theme": d, "headline": "", "fp": _fp_of(d, "")})
            return out
        except Exception:
            pass
    return []

def save_history(lst):
    try:
        with open(USED_TOPICS_FILE, "w", encoding="utf-8") as f:
            json.dump(lst[-MAX_USED_TOPICS:], f, ensure_ascii=False)
    except Exception:
        pass

HISTORY = load_history()
USED_SET = {d.get("theme", "") for d in HISTORY}

def _contain(a, b):
    return len(a & b) / min(len(a), len(b)) if a and b else 0.0

def too_similar(theme, headline):
    if headline and headline.lower() in [d.get("headline", "").lower() for d in HISTORY]:
        return True
    nt = _stem_tokens(theme + " " + headline)
    nh = _stem_tokens(headline)
    if not nt:
        return False
    for d in HISTORY:
        past_fp = set(d.get("fp") or [])
        if past_fp and _contain(nt, past_fp) >= 0.8:
            return True
        oh = _stem_tokens(d.get("headline", ""))
        if nh and oh and _contain(nh, oh) >= 0.8:
            return True
    return False


# =====================================================
# 2. GEMINI
# =====================================================
def _extract(response, marker, next_markers, clean=True):
    i = response.find(marker)
    if i == -1:
        return ""
    start = i + len(marker)
    ends = [response.find(m, start) for m in next_markers]
    ends = [e for e in ends if e != -1]
    end = min(ends) if ends else len(response)
    seg = response[start:end]
    return _clean(seg) if clean else seg.strip()

def _gemini_session():
    sess = requests.Session()
    sess.headers.update({"x-goog-api-key": GEMINI_API_KEY})
    if GEMINI_PROXY:
        sess.proxies = {"http": GEMINI_PROXY, "https": GEMINI_PROXY}
    return sess

def _gemini_call(model, prompt, sess, temp=0.5):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    return sess.post(url, json={
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": temp, "maxOutputTokens": 1500},
    }, timeout=(15, 240))

def _ask_once(prompt, temp=0.5):
    sess = _gemini_session()
    for model in GEMINI_MODELS:
        try:
            r = _gemini_call(model, prompt, sess, temp)
        except requests.exceptions.Timeout:
            print(f"    ⚠️ {model}: таймаут, след. модель...")
            continue
        
        if r.status_code == 404:
            print(f"    ⚠️ {model}: нет модели, пропускаю...")
            continue
            
        if r.status_code == 429:
            print(f"    ⚠️ {model}: 429 (превышен лимит), пробую следующую...")
            continue
            
        if r.status_code == 503:
            print(f"    ⚠️ {model}: 503 (перегрузка), жду 10с...")
            time.sleep(10)
            continue
            
        if r.status_code != 200:
            print(f"    ❌ {model} HTTP {r.status_code}: {r.text[:200]}")
            continue
            
        data = r.json()
        cands = data.get("candidates") or []
        if not cands:
            print(f"    ⚠️ {model}: пустой ответ (возможно, блокировка)")
            continue
            
        parts = cands[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
        if text:
            return text
            
    return ""

def ask_llm(prompt, temp=0.5):
    return _ask_once(prompt, temp)

def proofread_headline(headline):
    cur = headline
    for _ in range(2):
        try:
            out = _clean(_ask_once(PROOFREAD_PROMPT.format(headline=cur), 0.2))
            out = out.split("\n")[0].strip().strip('"«»')
            if not out or len(out) > 45:
                break
            if out == cur:
                return cur
            cur = out
        except Exception:
            break
    return cur


# =====================================================
# 3. ГЕНЕРАЦИЯ ПОСТА
# =====================================================
def _try_prompt(prompt, attempts, tag):
    for attempt in range(1, attempts + 1):
        try:
            response = ask_llm(prompt)
            if not response:
                print(f"    ⚠️ {tag} попытка {attempt}: модель не ответила")
                time.sleep(3 * attempt)
                continue
                
            raw_text = _extract(response, "ТЕКСТ:", ["ПРОМПТ:"], clean=False)
            
            if len(GARBLE_RE.findall(raw_text)) > 10:
                print(f"    ⚠️ {tag} попытка {attempt}: сильное искажение символов")
                continue
                
            theme = _extract(response, "ТЕМА:", ["ЗАГОЛОВОК:", "ТЕКСТ:", "ПРОМПТ:"])
            headline = _extract(response, "ЗАГОЛОВОК:", ["ТЕКСТ:", "ПРОМПТ:"])
            text = _clean(raw_text)
            img_prompt = _extract(response, "ПРОМПТ:", [])
            
            if not theme or not text or not img_prompt:
                print(f"    ⚠️ {tag} попытка {attempt}: неполный формат. Сырой: {response[:200]!r}")
                continue
                
            headline = proofread_headline(headline)
            norm = " ".join(theme.lower().split()).strip().rstrip(".,!?;:")
            
            if norm in USED_SET or too_similar(theme, headline):
                print(f"    ⚠️ {tag} попытка {attempt}: повтор/перефраз")
                continue
                
            fp = _fp_of(theme, headline, text)
            HISTORY.append({"theme": norm, "headline": headline, "fp": fp})
            USED_SET.add(norm)
            save_history(HISTORY)
            print(f"✅ Пост готов! Тема: «{theme}»")
            return headline, text, img_prompt
            
        except Exception as e:
            print(f"❌ {tag} ошибка (попытка {attempt}): {e}")
            time.sleep(3 * attempt)
    return "", "", ""

def generate_post():
    print(f"\n[{time.strftime('%H:%M:%S')}] Инсайт, генерирую (в базе {len(HISTORY)} тем)")
    spark = random.choice(SPARKS)
    recent = [d.get("theme", "") for d in HISTORY[-8:]]
    prompt = PROMPT + (
        f"\n\nСЛУЧАЙНАЯ ИСКРА (НЕ ограничение): {spark}.\n"
        f"НЕ ПОВТОРЯЙ недавние темы: {'; '.join(recent)}\n"
    )
    h, t, p = _try_prompt(prompt, 5, "основной")
    if not t:
        print("    ⚠️ Основной промпт не дал поста — пробую запасной...")
        h, t, p = _try_prompt(FALLBACK_PROMPT, 2, "запасной")
    return h, t, p


# =====================================================
# 4. КАРТИНКИ
# =====================================================
def _final_prompt(prompt):
    return f"{STYLE_PREFIX}{prompt}{OIL_SUFFIX}"

def generate_image_gemini(prompt):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_IMAGE_MODEL}:generateContent"
    sess = _gemini_session()
    for attempt in range(1, 5):
        try:
            r = sess.post(url, json={"contents": [{"parts": [{"text": _final_prompt(prompt)}]}]},
                          timeout=(15, 240))
            if r.status_code in (429, 503):
                print(f"    ⚠️ Gemini-image {r.status_code}, жду 30с ({attempt}/4)...")
                time.sleep(30)
                continue
            if r.status_code == 404:
                return None
            if r.status_code != 200:
                print(f"    ⚠️ Gemini-image HTTP {r.status_code}: {r.text[:200]}")
                time.sleep(3 * attempt)
                continue
            for cand in r.json().get("candidates", []):
                for part in cand.get("content", {}).get("parts", []):
                    inline = part.get("inlineData") or part.get("inline_data")
                    if inline and inline.get("data"):
                        img = Image.open(io.BytesIO(base64.b64decode(inline["data"]))).convert("RGB")
                        img.save("temp_post.jpg", format="JPEG", quality=92, optimize=False, progressive=False)
                        print(f"✅ Gemini-картинка ({os.path.getsize('temp_post.jpg')} байт)")
                        return "temp_post.jpg"
            time.sleep(3 * attempt)
        except Exception as e:
            print(f"    ⚠️ Gemini-image: {e}")
            time.sleep(3 * attempt)
    return None

def generate_image_cloudflare(prompt):
    url = (f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}"
           f"/ai/run/@cf/black-forest-labs/flux-1-schnell")
    sess = requests.Session()
    sess.headers.update({"Authorization": f"Bearer {CF_API_TOKEN}"})
    sess.proxies = {}
    for attempt in range(1, 4):
        print(f"[-] Cloudflare-картинка ({attempt}/3)...")
        try:
            r = sess.post(url, json={"prompt": _final_prompt(prompt)}, timeout=(10, 180))
            if r.status_code != 200:
                print(f"⚠️ Cloudflare HTTP {r.status_code}: {r.text[:150]}")
                time.sleep(2 * attempt)
                continue
            ct = r.headers.get("Content-Type", "")
            img_bytes = None
            if "json" in ct:
                res = r.json().get("result", {})
                b64 = res.get("image") if isinstance(res, dict) else res
                if b64:
                    img_bytes = base64.b64decode(b64)
            elif "image" in ct:
                img_bytes = r.content
            if not img_bytes:
                time.sleep(2 * attempt)
                continue
            img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
            img.save("temp_post.jpg", format="JPEG", quality=92, optimize=False, progressive=False)
            print(f"✅ Cloudflare-картинка ({os.path.getsize('temp_post.jpg')} байт)")
            return "temp_post.jpg"
        except Exception as e:
            print(f"⚠️ Cloudflare: {e}")
            time.sleep(3 * attempt)
    return None

def make_image(prompt):
    for round_num in range(1, 3):
        if IMAGE_ENGINE == "gemini":
            img = generate_image_gemini(prompt)
            if img:
                return img
            print("    ⚠️ Gemini не смог, пробую Cloudflare...")
        img = generate_image_cloudflare(prompt)
        if img:
            return img
        print(f"    ⚠️ Раунд {round_num}: картинки нет, повторяю...")
        time.sleep(5)
    return None


# =====================================================
# 5. ЗАГОЛОВОК НА КАРТИНКУ
# =====================================================
def add_text_to_image(image_path, headline):
    if not headline or not os.path.exists(image_path):
        return image_path
    try:
        img = Image.open(image_path).convert("RGBA")
        w, h = img.size
        font = None
        for path in ["C:\\Windows\\Fonts\\arialbd.ttf", "C:\\Windows\\Fonts\\arial.ttf",
                     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                     "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
            try:
                font = ImageFont.truetype(path, 48)
                break
            except Exception:
                continue
        if font is None:
            font = ImageFont.load_default()
        lines = textwrap.wrap(headline, width=22) or [headline]
        lh, pad = 58, 28
        box = len(lines) * lh + pad * 2
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(overlay).rectangle([(0, h - box), (w, h)], fill=(0, 0, 0, 170))
        img = Image.alpha_composite(img, overlay)
        d = ImageDraw.Draw(img)
        y = h - box + pad
        for ln in lines:
            bb = d.textbbox((0, 0), ln, font=font)
            d.text(((w - (bb[2] - bb[0])) / 2, y), ln, font=font, fill="white")
            y += lh
        img.convert("RGB").save(image_path, format="JPEG", quality=95)
        print(f"✅ Заголовок '{headline}' наложен")
        return image_path
    except Exception as e:
        print(f"⚠️ Наложение текста: {e}")
        return image_path


# =====================================================
# 6. ВК
# =====================================================
def vk_request(method, token, **params):
    params.update({"access_token": token, "v": VK_API_VERSION})
    return requests.post(f"https://api.vk.com/method/{method}", data=params, timeout=60).json()

def vk_upload_photo(image_path, gid):
    last = None
    for t in range(1, 4):
        try:
            up = vk_request("photos.getWallUploadServer", VK_TOKEN, group_id=gid)
            if "error" in up:
                raise RuntimeError(f"getWallUploadServer: {up['error']}")
            upload_url = up["response"]["upload_url"]
            sess = requests.Session()
            sess.proxies = {}
            with open(image_path, "rb") as f:
                r = sess.post(upload_url,
                              files={"file1": ("upload.jpg", f, "image/jpeg")}, timeout=120)
            try:
                ud = r.json()
            except Exception:
                raise RuntimeError(f"upload не JSON ({r.status_code}): {r.text[:200]!r}")
            if "error" in ud:
                raise RuntimeError(f"upload: {ud['error']}")
            if not ud.get("photo"):
                raise RuntimeError(f"пустой photo: {ud}")
            save = vk_request("photos.saveWallPhoto", VK_TOKEN, group_id=gid, **ud)
            if "error" in save:
                raise RuntimeError(f"saveWallPhoto: {save['error']}")
            ph = save["response"][0]
            if ph["owner_id"] > 0:
                print(f"    ⚠️ фото на личной стене (owner={ph['owner_id']}) — добавьте владельца токена в руководители!")
            return f"photo{ph['owner_id']}_{ph['id']}"
        except Exception as e:
            last = e
            print(f"    ⚠️ загрузка {t}/3: {e}")
            time.sleep(2 * t)
    raise RuntimeError(f"фото не загружено: {last}")

def post_to_vk(text, image_path=None):
    print("\n[-] ВК...")
    if not VK_GROUP_TOKEN or not VK_GROUP_ID:
        print("⚠️ пропуск ВК: нет токена/ID")
        return False
    if not image_path or not os.path.exists(image_path):
        print("🚫 Нет фото — ВК НЕ публикуем")
        return False
    gid = str(VK_GROUP_ID).lstrip("-")
    owner_id = -int(gid)
    print("    [1/2] Загружаю фото...")
    try:
        att = vk_upload_photo(image_path, gid)
        print(f"    ✅ Фото: {att}")
    except Exception as e:
        print(f"    🚫 Фото не загружено: {e} — ВК НЕ публикуем")
        return False
    text = final_text(text)
    if TG_CHANNEL_URL:
        text = f"{text}\n\n🔵 Посты каждый день и в Telegram:\n{TG_CHANNEL_URL}"
    print("    ОТПРАВКА ВК:", repr(text[:220]))
    print("    [2/2] Публикую пост...")
    params = {"owner_id": owner_id, "message": text, "from_group": 1, "attachments": att}
    post = vk_request("wall.post", VK_GROUP_TOKEN, **params)
    if "error" in post:
        print(f"    ❌ wall.post: {post['error']}")
        return False
    print(f"    ✅ ВК опубликован. ID: {post['response']['post_id']}")
    return True


# =====================================================
# 7. TELEGRAM
# =====================================================
def _tg_request(method, data=None, files=None):
    for attempt in range(1, 6):
        try:
            r = requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/{method}",
                              data=data, files=files, timeout=60)
            if r.status_code == 429:
                ra = r.json().get("parameters", {}).get("retry_after", 30)
                time.sleep(ra + 10 + attempt * 5)
                continue
            return r
        except Exception as e:
            print(f"⚠️ ТГ ({attempt}): {e}")
            time.sleep(10 * attempt)
    return None

def post_to_telegram(text, image_path=None):
    if not TG_TOKEN or not TG_CHANNEL:
        print("⚠️ пропуск ТГ: нет токена/канала")
        return False
    print("\n[-] Telegram...")
    if not image_path or not os.path.exists(image_path):
        print("🚫 Нет фото — Telegram НЕ публикуем")
        return False
    text = final_text(text)
    link = f"\n\n🔵 Посты каждый день и в ВК:\n{VK_GROUP_URL}" if VK_GROUP_URL else ""
    full = text + link
    if len(full) <= 1024:
        caption, extra = full, None
    else:
        caption, extra = final_text(text.split("\n")[0][:200]), full
    print("    ОТПРАВКА ТГ:", repr(caption[:220]))
    with open(image_path, "rb") as ph:
        r = _tg_request("sendPhoto",
                        data={"chat_id": TG_CHANNEL, "caption": caption},
                        files={"photo": ("image.jpg", ph, "image/jpeg")})
    ok = False
    if r is not None and r.status_code == 200:
        print("✅ Telegram: фото")
        ok = True
        if extra:
            r2 = _tg_request("sendMessage", data={"chat_id": TG_CHANNEL, "text": extra})
            if r2 is not None and r2.status_code == 200:
                print("✅ Telegram: полный текст")
            else:
                print(f"❌ ТГ текст: {r2.text[:200] if r2 is not None else 'нет ответа'}")
    else:
        print(f"❌ ТГ: {r.text[:200] if r is not None else 'нет ответа'}")
    return ok


# =====================================================
# 8. ПРОГОН
# =====================================================
def run_once():
    try:
        headline, text, img_prompt = generate_post()
        text = format_post(_clean(text))
        if not text or not img_prompt:
            print("🚫 ИТОГ: поста НЕТ — генерация не дала валидный текст/промпт")
            return False
        image_path = make_image(img_prompt)
        if not image_path:
            print("🚫 ИТОГ: поста НЕТ — картинка не получена ни одним движком")
            return False
        if headline:
            image_path = add_text_to_image(image_path, headline)
        ok_vk = post_to_vk(text, image_path)
        ok_tg = post_to_telegram(text, image_path)
        if image_path and os.path.exists(image_path):
            os.remove(image_path)
            print("🗑️ временный файл удалён")
        if ok_vk or ok_tg:
            print(f"✅ ИТОГ: пост опубликован (ВК={ok_vk}, ТГ={ok_tg})")
            return True
        print("🚫 ИТОГ: поста НЕТ — обе площадки отказали")
        return False
    except Exception as e:
        print(f"💥 ИТОГ: поста НЕТ — исключение: {e}")
        import traceback; traceback.print_exc()
        return False

if __name__ == "__main__":
    if os.getenv("RUN_ONCE") == "1":
        print("🚀 GitHub Actions: Инсайт дня")
        sys.exit(0 if run_once() else 1)
    else:
        print("🚀 локальный цикл: Инсайт дня")
        while True:
            run_once()
            time.sleep(14400)
