"""
streamlit_app.py
================
The easiest way to put the gallery guide online as a shareable link.

This is an alternative front end to the same engine (``guide_backend.GuideBackend``)
used by the FastAPI app — live AI answers when an OpenAI key is present, a no-cost
keyword demo when it isn't. Deploy it free on Streamlit Community Cloud (see README)
to get a public https://<your-app>.streamlit.app link.

Run locally:
    pip install -r requirements.txt
    streamlit run streamlit_app.py            # demo mode, no key
    # or set OPENAI_API_KEY first for live answers
"""
from __future__ import annotations

import html
import os
from urllib.parse import quote

import streamlit as st

# Inline SVG shown when an artwork has no image (or it fails to load) — a gold ◈
# on the cream tile, so no broken-image icon ever appears.
_PLACEHOLDER = "data:image/svg+xml;utf8," + quote(
    '<svg xmlns="http://www.w3.org/2000/svg" width="58" height="58">'
    '<rect width="58" height="58" rx="8" fill="#efe9db"/>'
    '<text x="29" y="38" font-size="26" text-anchor="middle" fill="#b0882d">◈</text></svg>'
)

# On Streamlit Cloud the key is stored in the app's Secrets; mirror it into the
# environment so museum_guide.py / guide_backend.py pick it up unchanged. Reading
# st.secrets raises when there's no secrets file (e.g. running locally), so guard it.
try:
    if not os.environ.get("OPENAI_API_KEY") and "OPENAI_API_KEY" in st.secrets:
        os.environ["OPENAI_API_KEY"] = st.secrets["OPENAI_API_KEY"]
except Exception:
    pass

from guide_backend import GuideBackend

NAVY, GOLD, CREAM = "#0C2340", "#b0882d", "#faf7f0"

SUGGESTIONS = [
    "Where is the chapel?",
    "What's on view right now?",
    "Tell me about the African art collection",
    "Who painted A Mayan Prince?",
    "Where can I get coffee?",
    "What's on the lower level?",
]

st.set_page_config(page_title="Gallery Guide · Raclin Murphy Museum",
                   page_icon="◈", layout="centered")


@st.cache_resource(show_spinner="Starting the gallery guide…")
def get_backend() -> GuideBackend:
    b = GuideBackend()
    b.warmup()           # build the vector store once (live mode only)
    return b


backend = get_backend()
mode = backend.status()["mode"]

# ---- styling -------------------------------------------------------------- #
st.markdown(f"""
<style>
  .stApp {{ background: {CREAM}; }}
  .block-container {{ padding-top: 1.2rem; max-width: 760px; }}
  .rmma-head {{ background: {NAVY}; color: #fff; border-radius: 14px;
     padding: 16px 20px; display: flex; align-items: center; justify-content: space-between; }}
  .rmma-head .t {{ font-family: Palatino, Georgia, serif; font-size: 18px; font-weight: 600; }}
  .rmma-head .s {{ color: {GOLD}; font-size: 11px; letter-spacing: 1.6px; text-transform: uppercase; }}
  .rmma-badge {{ font-size: 10.5px; letter-spacing: .6px; text-transform: uppercase;
     border: 1px solid rgba(255,255,255,.3); border-radius: 999px; padding: 4px 10px; }}
  .rmma-ans {{ font-family: Palatino, Georgia, serif; font-size: 17px; line-height: 1.6;
     background: #fff; border: 1px solid #e8e2d4; border-left: 3px solid {GOLD};
     border-radius: 6px 16px 16px 16px; padding: 14px 16px; }}
  .src {{ display: flex; gap: 12px; background: #fff; border: 1px solid #e8e2d4;
     border-radius: 12px; padding: 10px; margin-top: 8px; text-decoration: none; color: inherit; }}
  .src img {{ width: 58px; height: 58px; border-radius: 8px; object-fit: cover; background: #efe9db; }}
  .src .ph {{ width: 58px; height: 58px; border-radius: 8px; background: #efe9db; color: {GOLD};
     display: flex; align-items: center; justify-content: center; font-size: 22px; font-family: serif; }}
  .src .ti {{ font-family: Palatino, Georgia, serif; font-weight: 600; color: {NAVY}; font-size: 14.5px; }}
  .src .su {{ color: #6c6761; font-size: 12.5px; }}
  .src .ln {{ color: {GOLD}; font-size: 11.5px; }}
  .srclabel {{ font-size: 11px; letter-spacing: 1.4px; text-transform: uppercase; color: #6c6761; margin: 10px 2px 2px; }}
</style>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="rmma-head">
  <div><div class="t">◈ Raclin Murphy Museum of Art</div><div class="s">Gallery Guide</div></div>
  <div class="rmma-badge">{'Live' if mode == 'live' else 'Demo'}</div>
</div>
""", unsafe_allow_html=True)

if mode != "live":
    st.caption("Demo mode — keyword matches from the collection records, not the AI guide. "
               "Add an OpenAI key (Secrets on Streamlit Cloud, or OPENAI_API_KEY locally) for full answers.")


def sources_html(sources: list[dict]) -> str:
    if not sources:
        return ""
    rows = ['<div class="srclabel">Sources</div>']
    for s in sources:
        href = s.get("marble_url") or s.get("page_url") or ""
        thumb = s.get("thumb_url") or s.get("image_url") or ""
        # Streamlit sanitizes inline onerror handlers, so point straight at the
        # placeholder when there's no image; real IIIF thumbnails load on a host.
        src = html.escape(thumb) if thumb else _PLACEHOLDER
        img = f'<img src="{src}">'
        sub = " · ".join(x for x in [s.get("artist", ""), s.get("date", "")] if x) or s.get("locator", "")
        link = (f'<div class="ln">{"View on Marble" if s.get("marble_url") else "View page"} ↗</div>' if href else "")
        inner = (f'{img}<div><div class="ti">{html.escape(s.get("title", ""))}</div>'
                 f'<div class="su">{html.escape(sub)}</div>{link}</div>')
        rows.append(f'<a class="src" href="{html.escape(href)}" target="_blank">{inner}</a>' if href
                    else f'<div class="src">{inner}</div>')
    return "".join(rows)


if "messages" not in st.session_state:
    st.session_state.messages = []

# Replay history
for role, text, shtml in st.session_state.messages:
    with st.chat_message(role, avatar=("🏛️" if role == "assistant" else None)):
        if role == "assistant":
            st.markdown(f'<div class="rmma-ans">{html.escape(text)}</div>', unsafe_allow_html=True)
            if shtml:
                st.markdown(shtml, unsafe_allow_html=True)
        else:
            st.markdown(text)

# Welcome + suggestion chips (only before the first question)
clicked = None
if not st.session_state.messages:
    st.markdown("#### How can I help you explore?")
    st.write("Ask about an artwork, an artist, a gallery, what's on view, or how to find your way around.")
    cols = st.columns(2)
    for i, s in enumerate(SUGGESTIONS):
        if cols[i % 2].button(s, use_container_width=True):
            clicked = s

typed = st.chat_input("Ask about art, galleries, or directions…")
question = clicked or typed

if question:
    st.session_state.messages.append(("user", question, None))
    payload = backend.answer(question)
    st.session_state.messages.append(("assistant", payload["answer"], sources_html(payload.get("sources", []))))
    st.rerun()
