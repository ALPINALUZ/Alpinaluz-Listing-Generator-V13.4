import io
import json
import re
import zipfile
from datetime import date
from typing import Dict, List, Tuple

import streamlit as st

try:
    from openai import OpenAI
except Exception:
    OpenAI = None

st.set_page_config(page_title="Alpinaluz Listing Generator V13.4", layout="wide")

LANGS = {
    "ES": {"market": "Amazon.es", "name": "Español"},
    "FR": {"market": "Amazon.fr", "name": "Français"},
    "DE": {"market": "Amazon.de", "name": "Deutsch"},
    "IT": {"market": "Amazon.it", "name": "Italiano"},
    "NL": {"market": "Amazon.nl", "name": "Nederlands"},
    "PL": {"market": "Amazon.pl", "name": "Polski"},
    "PT": {"market": "Amazon.pt", "name": "Português"},
    "SE": {"market": "Amazon.se", "name": "Svenska"},
    "EN": {"market": "Amazon.co.uk", "name": "English"},
}
ALL_TARGETS = ["FR", "DE", "IT", "NL", "PL", "PT", "SE", "EN"]

FIELD_OPTIONS = {
    "产品类型": ["壁灯", "吊灯", "吸顶灯", "落地灯", "台灯", "镜前灯", "筒灯", "射灯"],
    "材质": ["钢", "铝", "铁", "木", "玻璃", "藤编", "布艺", "亚克力"],
    "颜色": ["黑色", "白色", "金色", "银色", "绿色", "红色", "蓝色", "粉色", "米色", "木色"],
    "灯头": ["E27", "E14", "GU10", "G9", "LED integrado"],
    "风格": ["现代", "极简", "北欧", "复古", "工业", "Wabi-sabi", "经典"],
    "适用空间": ["卧室", "客厅", "酒店", "公寓", "床头", "走廊", "书房", "餐厅"],
    "安装方式": ["壁挂", "吊装", "吸顶", "落地", "台面"],
    "室内/室外": ["室内", "室外"],
    "是否含灯泡": ["否", "是"],
}

VALUE_MAP = {
    "颜色": {
        "黑色": {"ES":"negro","FR":"noir","DE":"schwarz","IT":"nero","NL":"zwart","PL":"czarny","PT":"preto","SE":"svart","EN":"black"},
        "白色": {"ES":"blanco","FR":"blanc","DE":"weiß","IT":"bianco","NL":"wit","PL":"biały","PT":"branco","SE":"vit","EN":"white"},
        "金色": {"ES":"dorado","FR":"doré","DE":"gold","IT":"oro","NL":"goud","PL":"złoty","PT":"dourado","SE":"guld","EN":"gold"},
        "银色": {"ES":"plateado","FR":"argenté","DE":"silber","IT":"argento","NL":"zilver","PL":"srebrny","PT":"prateado","SE":"silver","EN":"silver"},
        "绿色": {"ES":"verde","FR":"vert","DE":"grün","IT":"verde","NL":"groen","PL":"zielony","PT":"verde","SE":"grön","EN":"green"},
        "红色": {"ES":"rojo","FR":"rouge","DE":"rot","IT":"rosso","NL":"rood","PL":"czerwony","PT":"vermelho","SE":"röd","EN":"red"},
        "蓝色": {"ES":"azul","FR":"bleu","DE":"blau","IT":"blu","NL":"blauw","PL":"niebieski","PT":"azul","SE":"blå","EN":"blue"},
        "粉色": {"ES":"rosa","FR":"rose","DE":"rosa","IT":"rosa","NL":"roze","PL":"różowy","PT":"rosa","SE":"rosa","EN":"pink"},
        "米色": {"ES":"beige","FR":"beige","DE":"beige","IT":"beige","NL":"beige","PL":"beżowy","PT":"bege","SE":"beige","EN":"beige"},
        "木色": {"ES":"madera natural","FR":"bois naturel","DE":"holzfarben","IT":"legno naturale","NL":"houtkleur","PL":"kolor drewna","PT":"madeira natural","SE":"träfärg","EN":"natural wood"},
    },
    "产品类型": {
        "壁灯": {"ES":"aplique de pared","FR":"applique murale","DE":"Wandleuchte","IT":"applique da parete","NL":"wandlamp","PL":"kinkiet","PT":"aplique de parede","SE":"vägglampa","EN":"wall light"},
        "吊灯": {"ES":"lámpara colgante","FR":"suspension","DE":"Pendelleuchte","IT":"lampada a sospensione","NL":"hanglamp","PL":"lampa wisząca","PT":"candeeiro suspenso","SE":"pendellampa","EN":"pendant light"},
        "吸顶灯": {"ES":"plafón","FR":"plafonnier","DE":"Deckenleuchte","IT":"plafoniera","NL":"plafondlamp","PL":"lampa sufitowa","PT":"plafon","SE":"taklampa","EN":"ceiling light"},
        "落地灯": {"ES":"lámpara de pie","FR":"lampadaire","DE":"Stehleuchte","IT":"lampada da terra","NL":"vloerlamp","PL":"lampa podłogowa","PT":"candeeiro de pé","SE":"golvlampa","EN":"floor lamp"},
        "台灯": {"ES":"lámpara de mesa","FR":"lampe de table","DE":"Tischlampe","IT":"lampada da tavolo","NL":"tafellamp","PL":"lampka stołowa","PT":"candeeiro de mesa","SE":"bordslampa","EN":"table lamp"},
    },
    "材质": {
        "钢": {"ES":"acero","FR":"acier","DE":"Stahl","IT":"acciaio","NL":"staal","PL":"stal","PT":"aço","SE":"stål","EN":"steel"},
        "铝": {"ES":"aluminio","FR":"aluminium","DE":"Aluminium","IT":"alluminio","NL":"aluminium","PL":"aluminium","PT":"alumínio","SE":"aluminium","EN":"aluminium"},
        "铁": {"ES":"hierro","FR":"fer","DE":"Eisen","IT":"ferro","NL":"ijzer","PL":"żelazo","PT":"ferro","SE":"järn","EN":"iron"},
        "木": {"ES":"madera","FR":"bois","DE":"Holz","IT":"legno","NL":"hout","PL":"drewno","PT":"madeira","SE":"trä","EN":"wood"},
        "玻璃": {"ES":"vidrio","FR":"verre","DE":"Glas","IT":"vetro","NL":"glas","PL":"szkło","PT":"vidro","SE":"glas","EN":"glass"},
    },
    "灯头": {
        "E27": {lang:"E27" for lang in LANGS},
        "E14": {lang:"E14" for lang in LANGS},
        "GU10": {lang:"GU10" for lang in LANGS},
        "G9": {lang:"G9" for lang in LANGS},
        "LED integrado": {"ES":"LED integrado","FR":"LED intégré","DE":"integrierte LED","IT":"LED integrato","NL":"geïntegreerde LED","PL":"zintegrowane LED","PT":"LED integrado","SE":"integrerad LED","EN":"integrated LED"},
    },
    "安装方式": {
        "壁挂": {"ES":"montaje en pared","FR":"montage mural","DE":"Wandmontage","IT":"montaggio a parete","NL":"wandmontage","PL":"montaż ścienny","PT":"montagem na parede","SE":"väggmontering","EN":"wall mounted"},
        "吊装": {"ES":"instalación colgante","FR":"suspension","DE":"hängende Montage","IT":"installazione sospesa","NL":"hangmontage","PL":"montaż wiszący","PT":"instalação suspensa","SE":"hängande montering","EN":"suspended installation"},
    },
    "室内/室外": {
        "室内": {"ES":"interior","FR":"intérieur","DE":"Innenbereich","IT":"interni","NL":"binnen","PL":"wewnętrzne","PT":"interior","SE":"inomhus","EN":"indoor"},
        "室外": {"ES":"exterior","FR":"extérieur","DE":"Außenbereich","IT":"esterni","NL":"buiten","PL":"zewnętrzne","PT":"exterior","SE":"utomhus","EN":"outdoor"},
    },
    "是否含灯泡": {
        "否": {"ES":"no incluida","FR":"non incluse","DE":"nicht enthalten","IT":"non inclusa","NL":"niet inbegrepen","PL":"brak w zestawie","PT":"não incluída","SE":"ingår ej","EN":"not included"},
        "是": {"ES":"incluida","FR":"incluse","DE":"enthalten","IT":"inclusa","NL":"inbegrepen","PL":"w zestawie","PT":"incluída","SE":"ingår","EN":"included"},
    },
}

TRAILING_BAD = {"and","with","for","of","para","con","pour","un","una","que","med","och","e","et","y","or","o","de"}


def init_state():
    defaults = {
        "model": "gpt-4.1-mini",
        "targets": ALL_TARGETS.copy(),
        "variant_neutral": True,
        "variant_scope": "标题+Search terms",
        "variant_fields": ["颜色"],
        "variant_terms": "",
        "es_locked": False,
        "max_title": 200,
        "min_title": 160,
        "min_bullet": 180,
        "max_bullet": 250,
        "max_search_terms": 250,
        "ean": "",
        "sku": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def get_client():
    key = st.session_state.get("openai_api_key", "").strip()
    if not key:
        return None
    if OpenAI is None:
        raise RuntimeError("缺少 openai 依赖，请先 pip install -r requirements.txt")
    return OpenAI(api_key=key)


def llm(prompt: str, system: str = "You are a senior Amazon marketplace SEO copywriter for lighting products.", temperature: float = 0.4) -> str:
    client = get_client()
    if client is None:
        raise RuntimeError("请先在左侧输入 OpenAI API Key")
    resp = client.chat.completions.create(
        model=st.session_state.get("model", "gpt-4.1-mini"),
        temperature=temperature,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
    )
    return resp.choices[0].message.content.strip()


def pick_value(label: str, key_prefix: str) -> str:
    mode_key = f"{key_prefix}__mode"
    val_key = f"{key_prefix}__val"
    custom_key = f"{key_prefix}__custom"
    options = FIELD_OPTIONS[label]
    if mode_key not in st.session_state:
        st.session_state[mode_key] = "预设"
    mode = st.radio(label, ["预设", "自定义"], horizontal=True, key=mode_key)
    if mode == "预设":
        return st.selectbox(f"{label}选项", options, key=val_key)
    return st.text_input(f"{label}自定义", key=custom_key)


def map_value(field: str, value: str, lang: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    if field in VALUE_MAP and value in VALUE_MAP[field]:
        return VALUE_MAP[field][value].get(lang, value)
    return value


def field_card_lines() -> List[str]:
    rows = []
    for field in ["产品类型", "材质", "颜色", "灯头", "安装方式", "室内/室外", "是否含灯泡"]:
        value = st.session_state.get(f"data::{field}", "")
        if not value:
            continue
        rows.append(f"【{field}】中文：{value}")
        for lang in ["ES", "FR", "DE", "IT", "NL", "PL", "PT", "SE", "EN"]:
            rows.append(f"{lang}：{map_value(field, value, lang)}")
        rows.append("")
    return rows


def collect_variant_terms() -> Dict[str, List[str]]:
    terms = {lang: [] for lang in LANGS}
    raw = st.session_state.get("variant_terms", "")
    extra = [x.strip() for x in raw.split(",") if x.strip()]
    for t in extra:
        low = t.lower()
        for lang in terms:
            terms[lang].append(low)
    if "颜色" in st.session_state.get("variant_fields", []):
        color = st.session_state.get("data::颜色", "")
        if color and color in VALUE_MAP.get("颜色", {}):
            for lang, val in VALUE_MAP["颜色"][color].items():
                terms[lang].append(val.lower())
    return {k: sorted(set(v), key=v.index) if v else [] for k, v in terms.items()}


def clean_variants(text: str, lang: str, section: str) -> str:
    scope = st.session_state.get("variant_scope", "标题+Search terms")
    keep = set()
    if scope == "仅标题":
        keep = {"TITLE"}
    elif scope == "标题+Search terms":
        keep = {"TITLE", "SEARCH TERMS"}
    elif scope == "全文":
        keep = {"TITLE", "BULLETS", "DESCRIPTION", "SEARCH TERMS", "A+"}
    elif scope == "完全中性":
        keep = set()
    if section in keep:
        return text
    terms = collect_variant_terms().get(lang, [])
    out = text
    for term in terms:
        if not term:
            continue
        out = re.sub(rf"(?i)\b{re.escape(term)}\b", "", out)
    out = re.sub(r"\s+", " ", out)
    out = re.sub(r"\s+([,.;:])", r"\1", out)
    out = re.sub(r",\s*,", ",", out)
    return out.strip(" ,;-–")


def ensure_title_length(title: str, lang: str, facts: str) -> str:
    max_len = int(st.session_state.get("max_title", 200))
    min_len = int(st.session_state.get("min_title", 160))
    title = title.strip()
    if len(title) <= max_len and not title.endswith(tuple(TRAILING_BAD)):
        return title
    last_good = title
    for _ in range(3):
        prompt = f"""
Rewrite this Amazon {lang} title so it is natural, complete, not cut off, and between {min_len} and {max_len} characters.
Rules:
- Keep brand and core product keywords.
- Do NOT include SKU or model number.
- Do NOT end with connectors like and/with/for/of/para/con/pour/un.
- Keep it natural, readable, and SEO-focused.
- Return TITLE only.

Facts:
{facts}

Current title:
{last_good}
"""
        new_title = llm(prompt, temperature=0.3).splitlines()[0].strip()
        new_title = re.sub(r"\b[A-Z0-9]{2,}-[A-Z0-9]{2,}\b", "", new_title).strip(" ,-–")
        if len(new_title) <= max_len and len(new_title) >= min_len and new_title.split()[-1].lower().strip(".,;:-") not in TRAILING_BAD:
            return new_title
        last_good = new_title
    # fallback to shortest complete candidate without hard cutting mid-word
    words = last_good.split()
    cur = []
    for w in words:
        candidate = (" ".join(cur + [w])).strip()
        if len(candidate) > max_len:
            break
        cur.append(w)
    fallback = " ".join(cur).strip(" ,-–")
    if fallback and fallback.split()[-1].lower().strip(".,;:-") in TRAILING_BAD:
        fallback = " ".join(fallback.split()[:-1]).strip(" ,-–")
    return fallback or last_good[:max_len].rsplit(" ", 1)[0].strip(" ,-–")


def trim_search_terms(text: str) -> str:
    max_len = int(st.session_state.get("max_search_terms", 250))
    text = re.sub(r"\s+", " ", text).strip(" ,")
    parts = [p.strip() for p in re.split(r",|\n", text) if p.strip()]
    out = []
    seen = set()
    for p in parts:
        p_low = p.lower()
        if p_low in seen:
            continue
        candidate = ", ".join(out + [p])
        if len(candidate) > max_len:
            break
        out.append(p)
        seen.add(p_low)
    return ", ".join(out)


def extract_section(text: str, tag: str) -> str:
    m = re.search(rf"\[{re.escape(tag)}\]\s*(.*?)(?=\n\[[^\n]+\]|\Z)", text, re.S)
    return m.group(1).strip() if m else ""


def parse_numbered_lines(block: str) -> List[str]:
    lines = []
    for line in block.splitlines():
        line = line.strip()
        if re.match(r"^\d+[\).：:.\-]\s*", line):
            line = re.sub(r"^\d+[\).：:.\-]\s*", "", line).strip()
        if line:
            lines.append(line)
    if len(lines) == 1:
        chunks = re.split(r"\s*(?=\d+[\).：:.\-]\s*)", block.strip())
        lines = []
        for c in chunks:
            c = re.sub(r"^\d+[\).：:.\-]\s*", "", c).strip()
            if c:
                lines.append(c)
    return lines




def parse_inline_aplus(block: str) -> List[Tuple[str, str, str]]:
    compact = re.sub(r"[\r\n]+", " ", block)
    compact = re.sub(r"\s+", " ", compact).strip()
    pattern = re.compile(
        r"模块\s*(\d+)\s*标题[:：]\s*(.*?)\s*模块\s*\1\s*正文[:：]\s*(.*?)\s*模块\s*\1\s*中文配图提示[:：]\s*(.*?)(?=\s*模块\s*\d+\s*标题[:：]|$)",
        re.S,
    )
    modules = []
    for m in pattern.finditer(compact):
        title = m.group(2).strip(" \n\t:：")
        body = m.group(3).strip(" \n\t:：")
        hint = m.group(4).strip(" \n\t:：")
        modules.append((title, body, hint))
    return modules

def render_stats(listing_text: str, prefix: str = ""):
    title = extract_section(listing_text, 'TITLE')
    bullets = parse_numbered_lines(extract_section(listing_text, 'BULLETS'))
    description = extract_section(listing_text, 'DESCRIPTION')
    search_terms = extract_section(listing_text, 'SEARCH TERMS')
    min_title = int(st.session_state.get('min_title', 160))
    max_title = int(st.session_state.get('max_title', 200))
    min_bullet = int(st.session_state.get('min_bullet', 180))
    max_bullet = int(st.session_state.get('max_bullet', 250))
    max_st = int(st.session_state.get('max_search_terms', 250))

    st.markdown(f"**{prefix}字数检测**")
    def row(label, value, ok, extra=''):
        color = '#e8f5e9' if ok else '#fdecea'
        st.markdown(f"<div style='background:{color};padding:10px 14px;border-radius:8px;margin:6px 0'>{label}: {value} 字符 {extra}</div>", unsafe_allow_html=True)
    row('标题', len(title), min_title <= len(title) <= max_title, f'/ 建议≥{min_title} / 建议≤{max_title}')
    for i in range(5):
        val = len(bullets[i]) if i < len(bullets) else 0
        row(f'五点{i+1}', val, min_bullet <= val <= max_bullet, f'/ 建议≥{min_bullet} / 建议≤{max_bullet}')
    row('长描述', len(description), len(description) >= 500, '/ 建议≥500')
    row('Search terms', len(search_terms), len(search_terms) <= max_st, f'/ 建议≤{max_st}')

def parse_aplus_block(block: str) -> List[Tuple[str, str, str]]:
    modules = []
    pattern = re.compile(
        r"模块\s*(\d+)\s*标题[:：]\s*(.*?)\n模块\s*\1\s*正文[:：]\s*(.*?)\n模块\s*\1\s*中文配图提示[:：]\s*(.*?)(?=\n\s*模块\s*\d+\s*标题[:：]|\Z)",
        re.S,
    )
    for m in pattern.finditer(block):
        modules.append((m.group(2).strip(), m.group(3).strip(), m.group(4).strip()))
    return modules


def normalize_aplus_text(block: str) -> str:
    modules = parse_aplus_block(block)
    if not modules:
        modules = parse_inline_aplus(block)
    if not modules:
        cleaned = re.sub(r"\s*(模块\s*\d+\s*标题[:：])", r"\n\1", block)
        cleaned = re.sub(r"\s*(模块\s*\d+\s*正文[:：])", r"\n\1", cleaned)
        cleaned = re.sub(r"\s*(模块\s*\d+\s*中文配图提示[:：])", r"\n\1", cleaned)
        return cleaned.strip()
    out = []
    for idx, (title, body, hint) in enumerate(modules, start=1):
        out.append(f"模块{idx} 标题：{title}")
        out.append(f"模块{idx} 正文：{body}")
        out.append(f"模块{idx} 中文配图提示：{hint}")
        out.append("")
    return "\n".join(out).strip()

def compose_listing(lang: str, core: Dict[str, str], explain: Dict[str, object]) -> str:
    out = [f"[{lang}]", "", "[TITLE]", core["title"], "", "[标题中文解释]", str(explain.get("title_cn", "")).strip(), ""]
    out += ["[BULLETS]"]
    for i, b in enumerate(core["bullets"], start=1):
        out.append(f"{i}. {b}")
    out += ["", "[五点中文解释]"]
    for i, b in enumerate(explain.get("bullets_cn", []), start=1):
        out.append(f"{i}. {b}")
    out += ["", "[DESCRIPTION]", core["description"], "", "[长描述中文解释]", str(explain.get("description_cn", "")).strip(), "", "[SEARCH TERMS]", core["search_terms"], "", "[Search Terms中文解释]", str(explain.get("search_terms_cn", "")).strip(), "", "[A+]", normalize_aplus_text(core["aplus"])]
    return "\n".join(out).strip() + "\n"


def generate_explain(lang: str, title: str, bullets: List[str], description: str, search_terms: str) -> Dict[str, object]:
    prompt = f"""
请严格根据以下 {lang} 原文生成中文释义。
规则：
- 只能解释原文里已有的信息，不能补充原文没有的颜色、SKU、数量、参数。
- 标题释义只解释标题。
- 五点释义必须一一对应原文五点。
- 长描述释义只概括原文长描述。
- Search terms 中文解释要说明这组词覆盖的搜索意图，不要留空。
- 输出 JSON。

TITLE:
{title}

BULLETS:
{json.dumps(bullets, ensure_ascii=False)}

DESCRIPTION:
{description}

SEARCH TERMS:
{search_terms}

JSON format:
{{
  "title_cn": "...",
  "bullets_cn": ["...","...","...","...","..."],
  "description_cn": "...",
  "search_terms_cn": "..."
}}
"""
    raw = llm(prompt, system="You produce strict JSON only.", temperature=0.2)
    return safe_json(raw, {"title_cn": "", "bullets_cn": ["", "", "", "", ""], "description_cn": "", "search_terms_cn": ""})


def safe_json(raw: str, fallback):
    txt = raw.strip()
    txt = re.sub(r"^```json|^```|```$", "", txt, flags=re.M).strip()
    try:
        return json.loads(txt)
    except Exception:
        m = re.search(r"\{.*\}", txt, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return fallback
        return fallback


def facts_for_prompt(lang: str) -> str:
    parts = {
        "Brand": st.session_state.get("brand", "Alpinaluz") or "Alpinaluz",
        "SKU": st.session_state.get("sku", ""),
        "EAN": st.session_state.get("ean", ""),
        "Product type": map_value("产品类型", st.session_state.get("data::产品类型", ""), lang),
        "Material": map_value("材质", st.session_state.get("data::材质", ""), lang),
        "Color": map_value("颜色", st.session_state.get("data::颜色", ""), lang),
        "Socket": map_value("灯头", st.session_state.get("data::灯头", ""), lang),
        "Style": map_value("风格", st.session_state.get("data::风格", ""), lang),
        "Use space": map_value("适用空间", st.session_state.get("data::适用空间", ""), lang),
        "Mounting": map_value("安装方式", st.session_state.get("data::安装方式", ""), lang),
        "Indoor/Outdoor": map_value("室内/室外", st.session_state.get("data::室内/室外", ""), lang),
        "Bulb included": map_value("是否含灯泡", st.session_state.get("data::是否含灯泡", ""), lang),
        "Keywords": st.session_state.get("keywords", ""),
        "Manual title": st.session_state.get("manual_title", ""),
        "Manual description": st.session_state.get("manual_description", ""),
        "Tech notes": st.session_state.get("tech_notes", ""),
        "Variant scope": st.session_state.get("variant_scope", ""),
        "Variant terms": st.session_state.get("variant_terms", ""),
    }
    files = st.session_state.get("uploaded_images", [])
    if files:
        parts["Uploaded images"] = ", ".join(f.name for f in files)
    return "\n".join(f"- {k}: {v}" for k, v in parts.items() if str(v).strip())


def build_core_prompt(lang: str, es_master: str = "") -> str:
    market = LANGS[lang]["market"]
    min_title = int(st.session_state.get("min_title", 160))
    max_title = int(st.session_state.get("max_title", 200))
    min_bullet = int(st.session_state.get("min_bullet", 180))
    max_bullet = int(st.session_state.get("max_bullet", 250))
    max_st = int(st.session_state.get("max_search_terms", 250))
    shared = f"""
Write native Amazon listing copy for {market} in {LANGS[lang]['name']}.
Rules:
- Do NOT include SKU/model code in title, bullets, description, search terms, or A+.
- Title must be natural and complete, between {min_title} and {max_title} characters.
- 5 bullets, each between {min_bullet} and {max_bullet} characters when possible.
- Search terms must stay within {max_st} characters total.
- Respect variant scope and do NOT place variant terms outside allowed sections.
- A+ must follow this structure exactly:
  * Module 1 = scene image copy (bedroom/living room/hotel use)
  * Module 2 = feature detail 1
  * Module 3 = feature detail 2
  * Module 4 = feature detail 3
  * Module 5 = second scene image copy
- For A+, output in Chinese labels but target-language content:
模块1 标题：...
模块1 正文：...
模块1 中文配图提示：...
...
模块5 ...
- Search terms should be native and clean. Do not include foreign-language color synonyms.
- Return JSON only.
"""
    if lang == "ES":
        extra = "Generate the Spanish master version first."
    else:
        extra = f"Use the ES master strategy below, but rewrite natively for {market}; do not literally translate.\n\nES MASTER:\n{es_master}"
    return f"{shared}\n{extra}\n\nFACTS:\n{facts_for_prompt(lang)}\n\nJSON format:\n{{\n  \"title\": \"...\",\n  \"bullets\": [\"...\",\"...\",\"...\",\"...\",\"...\"],\n  \"description\": \"...\",\n  \"search_terms\": \"...\",\n  \"aplus\": \"模块1 标题：...\\n模块1 正文：...\\n模块1 中文配图提示：...\\n...\"\n}}"


def sanitize_core(lang: str, core: Dict[str, object]) -> Dict[str, object]:
    title = str(core.get("title", "")).strip().replace("\n", " ")
    title = re.sub(r"\b[A-Z0-9]{2,}-[A-Z0-9]{2,}\b", "", title).strip(" ,-–")
    title = clean_variants(title, lang, "TITLE")
    title = ensure_title_length(title, lang, facts_for_prompt(lang))

    bullets = [str(x).strip().replace("\n", " ") for x in core.get("bullets", [])][:5]
    while len(bullets) < 5:
        bullets.append("")
    bullets = [clean_variants(b, lang, "BULLETS") for b in bullets]

    description = clean_variants(str(core.get("description", "")).strip(), lang, "DESCRIPTION")
    description = re.sub(r"\b[A-Z0-9]{2,}-[A-Z0-9]{2,}\b", "", description).strip(" ,-–")

    search_terms = clean_variants(str(core.get("search_terms", "")).strip(), lang, "SEARCH TERMS")
    search_terms = trim_search_terms(search_terms)
    # remove cross-language black leftovers if not allowed
    if st.session_state.get("variant_scope") != "标题+Search terms" and st.session_state.get("variant_scope") != "全文":
        search_terms = clean_variants(search_terms, lang, "FORCE_REMOVE")
        search_terms = trim_search_terms(search_terms)

    aplus = clean_variants(str(core.get("aplus", "")).strip(), lang, "A+")
    aplus = normalize_aplus_text(aplus)
    aplus = re.sub(r"\s*模块(\d+)\s*$", "", aplus, flags=re.M)

    return {"title": title, "bullets": bullets, "description": description, "search_terms": search_terms, "aplus": aplus}


def generate_core(lang: str, es_master: str = "") -> Dict[str, object]:
    raw = llm(build_core_prompt(lang, es_master), system="You write native Amazon listing JSON for lighting products. Output valid JSON only.", temperature=0.45)
    core = safe_json(raw, {"title": "", "bullets": ["", "", "", "", ""], "description": "", "search_terms": "", "aplus": ""})
    return sanitize_core(lang, core)


def export_zip() -> bytes:
    buf = io.BytesIO()
    sku = st.session_state.get("sku", "SKU") or "SKU"
    name = f"{sku}_{date.today().isoformat()}_AMAZON-LISTING.zip"
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if st.session_state.get("es_text"):
            zf.writestr("listing/ES_Listing.txt", st.session_state["es_text"])
        for lang, text in st.session_state.get("localized_texts", {}).items():
            zf.writestr(f"listing/{lang}_Listing.txt", text)
        zf.writestr("tech_specs/field_cards.txt", "\n".join(field_card_lines()))
        tech_lines = [
            f"SKU: {st.session_state.get('sku','')}",
            f"EAN: {st.session_state.get('ean','')}",
            f"品牌: {st.session_state.get('brand','Alpinaluz')}",
            "",
            *field_card_lines(),
        ]
        zf.writestr("tech_specs/manual_required_fields.txt", "\n".join(tech_lines))
    buf.seek(0)
    st.session_state["zip_name"] = name
    return buf.read()


init_state()

# Sidebar
with st.sidebar:
    st.header("API 与控制")
    st.text_input("OpenAI API Key", type="password", key="openai_api_key")
    st.selectbox("模型", ["gpt-4.1-mini", "gpt-4.1", "gpt-4o-mini"], key="model")
    st.markdown("### 长度控制")
    st.number_input("标题最小字符", min_value=80, max_value=220, key="min_title")
    st.number_input("标题最大字符", min_value=100, max_value=220, key="max_title")
    st.number_input("五点最小字符", min_value=80, max_value=260, key="min_bullet")
    st.number_input("五点最大字符", min_value=100, max_value=300, key="max_bullet")
    st.number_input("Search terms 最大字符", min_value=80, max_value=250, key="max_search_terms")
    st.divider()
    if st.button("清空生成结果（保留输入）"):
        for k in ["es_core", "es_explain", "es_text", "localized_texts", "es_locked"]:
            st.session_state.pop(k, None)
        st.success("已清空生成结果")
    if st.button("仅清空图片"):
        st.session_state["uploaded_images"] = []
        st.success("已清空图片")

st.title("Alpinaluz Listing Generator V13.4")
st.caption("ES 母版优先 → 各国本地 SEO 重写 → 每个语言附中文释义 → A+ 1/5 场景图，2/3/4 特性图")

left, right = st.columns([1.25, 1])

with left:
    st.subheader("1）基础资料")
    st.text_input("SKU", key="sku")
    st.text_input("EAN", key="ean")
    st.text_input("品牌", value=st.session_state.get("brand", "Alpinaluz"), key="brand")
    st.session_state["data::产品类型"] = pick_value("产品类型", "data::产品类型")
    st.session_state["data::材质"] = pick_value("材质", "data::材质")
    st.session_state["data::颜色"] = pick_value("颜色", "data::颜色")
    st.session_state["data::灯头"] = pick_value("灯头", "data::灯头")
    st.session_state["data::风格"] = pick_value("风格", "data::风格")
    st.session_state["data::适用空间"] = pick_value("适用空间", "data::适用空间")
    st.session_state["data::安装方式"] = pick_value("安装方式", "data::安装方式")
    st.session_state["data::室内/室外"] = pick_value("室内/室外", "data::室内/室外")
    st.session_state["data::是否含灯泡"] = pick_value("是否含灯泡", "data::是否含灯泡")
    st.text_area("SEO 关键词", key="keywords", height=90)
    st.text_area("技术备注", key="tech_notes", height=90)
    st.text_area("手动标题（可选）", key="manual_title", height=80)
    st.text_area("手动长描述（可选）", key="manual_description", height=100)
    files = st.file_uploader("上传图片（可多张）", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True)
    if files is not None:
        st.session_state["uploaded_images"] = files
    if st.session_state.get("uploaded_images"):
        st.info("已上传图片：" + ", ".join(f.name for f in st.session_state["uploaded_images"]))

    st.subheader("2）变体控制")
    st.checkbox("启用变体中性模式", key="variant_neutral")
    st.multiselect("变体字段", ["颜色", "尺寸", "功率", "色温", "套装数量", "左右款"], key="variant_fields")
    st.selectbox("变体体现范围", ["仅标题", "标题+Search terms", "全文", "完全中性"], key="variant_scope")
    st.text_input("变体词/短语（多个用逗号隔开）", key="variant_terms", help="例如：Negro, lote 2 blanco")

with right:
    st.subheader("3）字段对照卡预览")
    lines = field_card_lines()
    if lines:
        st.text_area("字段对照", value="\n".join(lines), height=450)
    else:
        st.info("先填写左侧字段，这里会显示各国语言对照。")

st.subheader("4）生成流程")
col1, col2, col3 = st.columns([1, 1, 1.5])
with col1:
    if st.button("生成 ES 母版", type="primary"):
        try:
            with st.spinner("正在生成 ES 母版..."):
                core = generate_core("ES")
                explain = generate_explain("ES", core["title"], core["bullets"], core["description"], core["search_terms"])
                st.session_state["es_core"] = core
                st.session_state["es_explain"] = explain
                st.session_state["es_text"] = compose_listing("ES", core, explain)
                st.session_state["es_locked"] = False
        except Exception as e:
            st.error(str(e))
with col2:
    if st.button("锁定 ES 母版"):
        if st.session_state.get("es_text"):
            st.session_state["es_locked"] = True
            st.success("ES 已锁定")
        else:
            st.warning("请先生成 ES 母版")
with col3:
    st.multiselect("目标国家", ALL_TARGETS, key="targets")

if st.session_state.get("es_text"):
    st.subheader("ES 母版预览")
    st.text_area("ES", st.session_state["es_text"], height=700)
    render_stats(st.session_state["es_text"], "ES ")

if st.button("生成各国版本"):
    if not st.session_state.get("es_text"):
        st.error("请先生成 ES 母版")
    elif not st.session_state.get("es_locked"):
        st.error("请先锁定 ES 母版")
    else:
        try:
            localized = {}
            es_master = st.session_state["es_text"]
            with st.spinner("正在生成各国版本..."):
                for lang in st.session_state.get("targets", []):
                    core = generate_core(lang, es_master)
                    explain = generate_explain(lang, core["title"], core["bullets"], core["description"], core["search_terms"])
                    localized[lang] = compose_listing(lang, core, explain)
            st.session_state["localized_texts"] = localized
        except Exception as e:
            st.error(str(e))

if st.session_state.get("localized_texts"):
    st.subheader("5）各国预览")
    tabs = st.tabs(list(st.session_state["localized_texts"].keys()))
    for tab, lang in zip(tabs, st.session_state["localized_texts"].keys()):
        with tab:
            with st.expander(f"展开查看 {lang} 完整内容", expanded=True):
                st.text_area(lang, st.session_state["localized_texts"][lang], height=760)
                render_stats(st.session_state["localized_texts"][lang], f"{lang} ")

zip_bytes = export_zip()
st.download_button(
    "下载 ZIP",
    data=zip_bytes,
    file_name=st.session_state.get("zip_name", f"SKU_{date.today().isoformat()}_AMAZON-LISTING.zip"),
    mime="application/zip",
)
