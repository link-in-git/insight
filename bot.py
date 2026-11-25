import requests
import time
import random
import os
import base64
import io
import json
import textwrap
from PIL import Image, ImageDraw, ImageFont

# ================= НАСТРОЙКИ =================
NICHE = os.getenv("NICHE", "insight")   # insight | archive | aesthetics

TG_TOKEN = os.getenv("TG_TOKEN", "")
TG_CHANNEL = os.getenv("TG_CHANNEL", "")
VK_TOKEN = os.getenv("VK_TOKEN", "")
VK_GROUP_TOKEN = os.getenv("VK_GROUP_TOKEN", "")
VK_GROUP_ID = os.getenv("VK_GROUP_ID", "")
VK_API_VERSION = "5.199"
CF_ACCOUNT_ID = os.getenv("CF_ACCOUNT_ID", "")
CF_API_TOKEN = os.getenv("CF_API_TOKEN", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_PROXY = os.getenv("GEMINI_PROXY", "")
GEMINI_MODELS = [
    "gemini-flash-latest", "gemini-flash-lite-latest",
    "gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash",
]
GEMINI_IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")
IMAGE_ENGINE = os.getenv("IMAGE_ENGINE", "gemini")
USED_TOPICS_FILE = os.getenv("USED_TOPICS_FILE", "used_topics.json")
MAX_USED_TOPICS = 1000

# ================= ПРОМПТЫ ПО НИШАМ =================
PROMPTS = {
"insight": """
Ты — эксперт по популярной психологии и продуктивности. Канал «Инсайт дня».

ШАГ 1: ПРИДУМАЙ ТЕМУ.
Конкретная everyday-проблема или ситуация, знакомая каждому (не абстракция вроде 'психология').
Примеры: 'почему мы откладываем важное до последнего', 'как перестать сравнивать себя с другими',
'почему после обеда клонит в сон'. ОДНА конкретная проблема.

ПРАВДИВОСТЬ (критично): только РЕАЛЬНЫЕ, научно подтверждённые факты и механизмы.
НЕ выдумывай исследования, цифры, цитаты, названия институтов. Не уверен — пиши общий, но верный совет.

ШАГ 2: ПОСТ.
1. Хук (первая строка, до 12 слов): цепляющее утверждение/вопрос, ломающее ожидание.
2. Тело (400-600 символов): 2-3 применимых совета или объяснение механизма простым языком.
   Короткие абзацы, эмодзи-якоря (🧠 ⚡ 🎯 💡).
3. Финал: призыв '📌 Сохрани, чтобы не потерять' или 'Перешли тому, кому это нужно'
   + ПРОСТОЙ вопрос для комментариев ('А у вас так бывает?', 'Что попробуете первым?').
4. ЗАГОЛОВОК до 35 символов для картинки.
5. ПРОМПТ на АНГЛИЙСКОМ: начни с 'Surreal conceptual oil painting, visible brushstrokes, palette knife texture,'
   затем КРАТКО (до 25 слов) сюрреалистичную ВИЗУАЛЬНУЮ МЕТАФОРУ проблемы (не человек за столом).
   Мазок и фактура масла на каждой поверхности. Цвета любые. НЕ smooth/flat/vector/airbrush/photo/3d, без текста.

Формат строго (без вступлений, без markdown):
ТЕМА: [5-10 слов]
ЗАГОЛОВОК: [...]
ТЕКСТ: [хук + тело + призыв + вопрос]
ПРОМПТ: [англ. метафора маслом]
""",
"archive": """
Ты — ведущий канала «Архив необъяснимого» о реальных загадках науки и истории.

ШАГ 1: ПРИДУМАЙ ТЕМУ.
Конкретный, удивительный, МАЛОИЗВЕСТНЫЙ, но РЕАЛЬНЫЙ факт или явление.
Примеры: 'почему у осьминога три сердца и голубая кровь', 'город, обнаруженный подо льдами Антарктиды',
'почему некоторые люди видят сны в ч/б'. ОДНО конкретное явление.

ПРАВДИВОСТЬ (критично): только ПРОВЕРЕННЫЕ факты. НЕ выдумывай институты, годы, цифры, события.
Спорный факт — помечай ('учёные до сих пор спорят...'). Лучше один настоящий, чем три выдуманных.

ШАГ 2: ПОСТ.
1. Хук (до 15 слов): интрига, ломающая привычное представление.
2. Тело (500-700 символов): мини-детектив с РЕАЛЬными именами, годами, местами, цифрами.
   2-3 коротких абзаца, эмодзи (🔬 🌊 🧬 ).
3. Финал: ВОПРОС для комментариев ('Как думаете, почему так?', 'А вы знали?')
   + мягкий призыв ('Подпишись, если любишь такие загадки — здесь они каждый день').
4. ЗАГОЛОВОК до 40 символов.
5. ПРОМПТ на АНГЛИЙСКОМ: начни с 'Dark academic oil painting, chiaroscuro, dramatic candlelight, archival mystery, visible brushstrokes, canvas texture,'
   затем КРАТКО (до 25 слов) сцену-иллюстрацию факта. Мазок и фактура масла. Цвета любые.
   НЕ smooth/flat/vector/airbrush/photo/3d, без текста.

Формат строго (без вступлений, без markdown):
ТЕМА: [5-10 слов]
ЗАГОЛОВОК: [...]
ТЕКСТ: [хук + тело + вопрос + призыв]
ПРОМПТ: [англ. сцена маслом]
""",
"aesthetics": """
Ты — автор атмосферных постов канала «Эстетика момента».

ШАГ 1: ПРИДУМАЙ ТЕМУ.
Конкретная узнаваемая сцена/место, вызывающая эмоцию (не абстракция).
Примеры: 'дождь за окном кафе в 9 вечера', 'пустая платформа метро в 6 утра'. ОДНА сцена.

ШАГ 2: ПОСТ.
1. Очень короткий текст (1-3 предложения, до 180 символов): ностальгия/уют/меланхолия.
   ОДИН сенсорный détail (свет/звук/запах/текстура).
2. Финал: простой вопрос для комментариев.
3. ЗАГОЛОВОК до 30 символов.
4. ПРОМПТ на АНГЛИЙСКОМ: начни с 'Traditional oil painting on canvas, visible brushstrokes, palette knife texture, impasto,'
   затем КРАТКО (до 25 слов) сцену. Мазок и фактура масла на каждой поверхности. Цвета любые.
   НЕ smooth/flat/vector/airbrush/photo/3d, без текста.

Формат строго (без вступлений, без markdown):
ТЕМА: [5-10 слов]
ЗАГОЛОВОК: [...]
ТЕКСТ: [короткий текст + вопрос]
ПРОМПТ: [англ. сцена маслом]
""",
}

# ================= ОСИ РАЗНООБРАЗИЯ =================
AXES = {
"insight": [
    ["сон и утро", "работа и дедлайны", "деньги и траты", "отношения и границы", "привычки", "тревога и стресс", "память и внимание", "соцсети и сравнение"],
    ["правило/лайфхак", "3 признака", "парадокс", "развенчание мифа", "механизм мозга"],
    ["на работе", "дома вечером", "в транспорте", "перед сном", "в магазине", "в разговоре"],
],
"archive": [
    ["океан и глубины", "космос", "мозг и восприятие", "история и археология", "животные и эволюция", "физика и парадоксы", "земля и климат", "медицина и тело"],
    ["неожиданное открытие", "аномалия", "эволюционная адаптация", "историческое совпадение", "забытый артефакт"],
    ["античность", "19 век", "20 век", "современность", "вне времени"],
],
"aesthetics": [
    ["рассвет", "золотой час", "сумерки", "глубокая ночь", "раннее утро"],
    ["весна", "лето", "осень", "зима"],
    ["мегаполис", "провинция", "интерьер", "побережье", "горы", "лес", "транспорт", "крыши"],
    ["уют", "меланхолия", "умиротворение", "одиночество", "предвкушение"],
],
}

# ================= СТИЛЬ КАРТИНОК (масло, мазок) =================
STYLE_PREFIX = {
"insight": "Surreal conceptual oil painting, visible brushstrokes, palette knife texture, dreamlike metaphor. ",
"archive": "Dark academic oil painting, chiaroscuro, dramatic candlelight, archival mystery, visible brushstrokes, canvas texture. ",
"aesthetics": "Traditional oil painting on canvas, visible brushstrokes, palette knife texture, impasto. ",
}
OIL_SUFFIX = (
    ", traditional oil painting on canvas, visible brushstrokes and palette knife texture, "
    "impasto paint ridges catching light, linen canvas showing through, painterly not photographic, "
    "no smooth surfaces, no flat shading, no vector, no airbrush, no photorealism, no 3d, "
    "no artifacts, no deformed anatomy, no text, no letters, no watermark"
)


# =====================================================
# 1. ИСТОРИЯ ТЕМ
# =====================================================
def load_used_topics():
    if os.path.exists(USED_TOPICS_FILE):
        try:
            with open(USED_TOPICS_FILE, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception:
            pass
    return set()

def save_used_topics(s):
    try:
        with open(USED_TOPICS_FILE, "w", encoding="utf-8") as f:
            json.dump(list(s)[-MAX_USED_TOPICS:], f, ensure_ascii=False)
    except Exception:
        pass

USED_TOPICS = load_used_topics()

def variety_block():
    picks = "; ".join(random.choice(a) for a in AXES.get(NICHE, []) if a)
    recent = random.sample(sorted(USED_TOPICS), min(8, len(USED_TOPICS))) if USED_TOPICS else []
    return (
        f"\n\nОБЯЗАТЕЛЬНЫЕ ПАРАМЕТРЫ ЭТОГО ПОСТА (для разнообразия): {picks}.\n"
        "АНТИ-КЛИШЕ: не повторяй избитые формулировки и образы; знакомое поверни необычно.\n"
        f"НЕ ПОВТОРЯЙ недавние темы и близкие варианты: {'; '.join(recent)}\n"
    )


# =====================================================
# 2. GEMINI (текст)
# =====================================================
def _extract(response, marker, next_markers):
    i = response.find(marker)
    if i == -1:
        return ""
    start = i + len(marker)
    ends = [response.find(m, start) for m in next_markers]
    ends = [e for e in ends if e != -1]
    end = min(ends) if ends else len(response)
    return response[start:end].strip().replace("**", "").replace("`", "").strip()

def _gemini_session():
    sess = requests.Session()
    sess.headers.update({"x-goog-api-key": GEMINI_API_KEY})
    if GEMINI_PROXY:
        sess.proxies = {"http": GEMINI_PROXY, "https": GEMINI_PROXY}
    return sess

def _gemini_call(model, prompt, sess):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    return sess.post(url, json={
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.9, "maxOutputTokens": 1500},
    }, timeout=(15, 240))

def ask_llm(prompt):
    sess = _gemini_session()
    for model in GEMINI_MODELS:
        for attempt in range(1, 3):
            try:
                r = _gemini_call(model, prompt, sess)
            except requests.exceptions.Timeout:
                print(f"    ⚠️ {model}: таймаут, след. модель...")
                break
            if r.status_code == 404:
                print(f"    ⚠️ {model}: нет модели, пропускаю...")
                break
            if r.status_code in (429, 503):
                print(f"    ⚠️ {model}: {r.status_code}, жду 25с...")
                time.sleep(25)
                continue
            if r.status_code != 200:
                print(f"    ❌ {model} HTTP {r.status_code}: {r.text[:200]}")
                break
            data = r.json()
            cands = data.get("candidates") or []
            if not cands:
                break
            parts = cands[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts).strip()
            if text:
                return text
            break
    raise RuntimeError("Ни одна модель Gemini не ответила")


# =====================================================
# 3. ГЕНЕРАЦИЯ ПОСТА
# =====================================================
def generate_post():
    print(f"\n[{time.strftime('%H:%M:%S')}] Ниша={NICHE}, генерирую пост (в базе {len(USED_TOPICS)} тем)")
    for attempt in range(1, 6):
        try:
            response = ask_llm(PROMPTS[NICHE] + variety_block())
            theme = _extract(response, "ТЕМА:", ["ЗАГОЛОВОК:", "ТЕКСТ:", "ПРОМПТ:"])
            headline = _extract(response, "ЗАГОЛОВОК:", ["ТЕКСТ:", "ПРОМПТ:"])
            text = _extract(response, "ТЕКСТ:", ["ПРОМПТ:"])
            img_prompt = _extract(response, "ПРОМПТ:", [])
            if not theme or not text or not img_prompt:
                print(f"    ⚠️ Попытка {attempt}: неполный ответ...")
                continue
            norm = " ".join(theme.lower().split()).strip().rstrip(".,!?;:")
            if norm in USED_TOPICS:
                print(f"    ⚠️ Попытка {attempt}: тема уже была...")
                continue
            USED_TOPICS.add(norm)
            save_used_topics(USED_TOPICS)
            print(f"✅ Пост готов! Тема: «{theme}»")
            return headline, text, img_prompt
        except Exception as e:
            print(f"❌ Ошибка ИИ (попытка {attempt}): {e}")
            time.sleep(3 * attempt)
    return "", "", ""


# =====================================================
# 4. КАРТИНКИ
# =====================================================
def _final_prompt(prompt):
    return f"{STYLE_PREFIX.get(NICHE, STYLE_PREFIX['aesthetics'])}{prompt}{OIL_SUFFIX}"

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
        print(f"[-] Cloudflare-запасной ({attempt}/3)...")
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
    if IMAGE_ENGINE == "gemini":
        img = generate_image_gemini(prompt)
        if img:
            return img
        print("    ⚠️ Gemini не смог, аварийно Cloudflare...")
    return generate_image_cloudflare(prompt)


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
            sess = requests.Session()
            sess.proxies = {}
            with open(image_path, "rb") as f:
                r = sess.post(up["response"]["upload_url"],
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
        print("⚠️ пропуск ВК")
        return
    gid = str(VK_GROUP_ID).lstrip("-")
    att = None
    if image_path and os.path.exists(image_path):
        try:
            att = vk_upload_photo(image_path, gid)
            print(f"    ✅ фото: {att}")
        except Exception as e:
            print(f"    ⚠️ фото не загружено: {e}")
    params = {"owner_id": -int(gid), "message": text, "from_group": 1}
    if att:
        params["attachments"] = att
    post = vk_request("wall.post", VK_GROUP_TOKEN, **params)
    if "error" in post:
        print(f"    ❌ wall.post: {post['error']}")
    else:
        print(f"    ✅ ВК ID: {post['response']['post_id']}")


# =====================================================
# 7. TELEGRAM (retry 429)
# =====================================================
def post_to_telegram(text, image_path=None):
    if not TG_TOKEN or not TG_CHANNEL:
        return
    print("\n[-] Telegram...")
    for attempt in range(1, 6):
        try:
            if image_path and os.path.exists(image_path):
                with open(image_path, "rb") as ph:
                    r = requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/sendPhoto",
                                      data={"chat_id": TG_CHANNEL, "caption": text[:1024]},
                                      files={"photo": ("image.jpg", ph, "image/jpeg")}, timeout=60)
            else:
                r = requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
                                  json={"chat_id": TG_CHANNEL, "text": text[:1024]}, timeout=60)
            if r.status_code == 429:
                ra = r.json().get("parameters", {}).get("retry_after", 30)
                wait = ra + 10 + attempt * 5
                print(f"    ⚠️ ТГ 429, жду {wait}с ({attempt}/5)...")
                time.sleep(wait)
                continue
            if r.status_code == 200:
                print("✅ Telegram опубликовано")
                return
            print(f"❌ ТГ {r.status_code}: {r.text[:200]}")
            return
        except Exception as e:
            print(f"⚠️ ТГ ({attempt}): {e}")
            time.sleep(10 * attempt)
    print("❌ ТГ: не удалось после 5 попыток")


# =====================================================
# 8. ПРОГОН
# =====================================================
def run_once():
    try:
        headline, text, img_prompt = generate_post()
        if text and img_prompt:
            image_path = make_image(img_prompt)
            if image_path and headline:
                image_path = add_text_to_image(image_path, headline)
            post_to_vk(text, image_path)
            post_to_telegram(text, image_path)
            if image_path and os.path.exists(image_path):
                os.remove(image_path)
                print("🗑️ временный файл удалён")
    except Exception as e:
        print(f"💥 {e}")
        import traceback; traceback.print_exc()

if __name__ == "__main__":
    if os.getenv("RUN_ONCE") == "1":
        print(f"🚀 GitHub Actions, ниша={NICHE}")
        run_once()
    else:
        print(f"🚀 локальный цикл, ниша={NICHE}")
        while True:
            run_once()
            time.sleep(10800)
