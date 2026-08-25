# מסכם מאמרים — סנדבוקס לשיעור "תכנון פיצ'ר AI"
# הרצה:  streamlit run app.py
# מפתח:  .streamlit/secrets.toml  →  ANTHROPIC_API_KEY = "sk-ant-..."

import time

import anthropic
import streamlit as st

# ============================================================
# שכבה 3 — מודל: הקריאה ל-Anthropic, מבודדת לחלוטין.
# זו הפונקציה היחידה בקובץ שמדברת עם ה-API.
# החלפת ספק = החלפת השכבה הזו בלבד.
# ============================================================

def call_claude(model: str, prompt: str, temperature: float, max_tokens: int):
    client = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])
    return client.messages.create(
        model=model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )


# ============================================================
# שכבה 2 — לוגיקה/שירות: בניית הפרומפט וחישובי עזר.
# אין כאן Streamlit ואין קריאות רשת ישירות — רק לוגיקה של הפיצ'ר.
# ============================================================



def build_prompt(article_text: str, summary_type: str) -> str:
    # הנקודה הפדגוגית: המשתמשת לא כותבת פרומפט.
    # הקוד בונה אותו מהבחירה שלה — זה פיצ'ר, לא צ'אט.
    if summary_type == "קצר":
        instruction = "סכם את המאמר הבא בפסקה אחת קצרה , בעברית."
    else:  # "נקודות עיקריות"
        instruction = "הצג את הנקודות העיקריות של המאמר הבא כרשימה ממוספרת, בעברית."
    return f"{instruction}\n\nהמאמר:\n{article_text}"


def summarize(article_text: str, summary_type: str,
              model: str, temperature: float, max_tokens: int) -> dict:
    prompt = build_prompt(article_text, summary_type)

    start = time.perf_counter()
    response = call_claude(model, prompt, temperature, max_tokens)
    seconds = time.perf_counter() - start

    # input_price, output_price = PRICING[model]
    tokens_in = response.usage.input_tokens
    tokens_out = response.usage.output_tokens
    # cost = (tokens_in * input_price + tokens_out * output_price) / 1_000_000

    # response.content הוא רשימת בלוקים; במודלים עם חשיבה (כמו Opus 5)
    # הבלוק הראשון הוא ThinkingBlock — לכן מסננים לפי סוג במקום לקחת [0].
    summary = "".join(block.text for block in response.content if block.type == "text")

    return {
        "summary": summary,
        "prompt": prompt,
        "seconds": seconds,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        # "cost_usd": cost,
    }


# ============================================================
# שכבה 1 — UI: Streamlit בלבד, אפס לוגיקת AI.
# השכבה הזו רק אוספת קלט, קוראת ל-summarize ומציגה תוצאה.
# ============================================================

st.set_page_config(page_title="מסכם מאמרים", page_icon="📰")
# קוסמטיקה בלבד — יישור לימין
st.markdown("<style>.stApp { direction: rtl; }</style>", unsafe_allow_html=True)

st.title("📰 מסכם מאמרים")
st.caption("סנדבוקס לשיעור: פיצ'ר AI בשלוש שכבות")

# --- סיידבר: כפתורי המכונה ---
MODELS = {
    "Haiku 4.5 — זול ומהיר": "claude-haiku-4-5",
    "Sonnet 5 — חזק ויקר יותר": "claude-sonnet-5",
    "opus 5 — הכי חזק, הכי יקר": "claude-opus-5",
}
with st.sidebar:
    st.header("הגדרות")
    model_label = st.radio("מודל", list(MODELS), index=1)
    temperature = st.slider("Temperature", 0.0, 1.0, 0.3, 0.1)
    max_tokens = st.slider("Max tokens", 100, 2000, 500, 100)
    show_prompt = st.checkbox("הצג את הפרומפט שנשלח")

# --- קלט המשתמשת ---
article_text = st.text_area("הדביקו כאן את טקסט המאמר", height=250)
summary_type = st.radio("סוג סיכום", ["קצר", "נקודות עיקריות"], horizontal=True)

if st.button("סכמי לי", type="primary"):
    with st.spinner("מסכם..."):
        result = summarize(article_text, summary_type,
                           MODELS[model_label], temperature, max_tokens)

    st.subheader("הסיכום")
    st.write(result["summary"])

    col1, col2, col3 = st.columns(3)
    col1.metric("זמן תגובה", f'{result["seconds"]:.1f} שניות')
    col2.metric("טוקנים (קלט / פלט)", f'{result["tokens_in"]} / {result["tokens_out"]}')
    # col3.metric("עלות משוערת", f'${result["cost_usd"]:.4f}')

    if show_prompt:
        st.subheader("הפרומפט שנשלח")
        st.code(result["prompt"], language=None)


# ============================================================
# מה שחסר כאן בכוונה — זה המפגש הבא:
#   - try/except: מה קורה כשהמפתח שגוי? כשאין אינטרנט?
#   - validation: מה קורה כשלוחצים "סכמי לי" עם תיבה ריקה?
#     כשמדביקים מאמר ארוך מדי?
#   - guardrails: מה קורה כשה"מאמר" מכיל הוראות למודל?
# נסו לשבור את האפליקציה — ותביאו את השברים לשיעור.
# ============================================================
