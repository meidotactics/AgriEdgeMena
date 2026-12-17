"""Design tokens + CSS from the Figma 'Design System' canvas (Colors, Typography, Spacing)."""
import streamlit as st

TOKENS = {
    "primary": "#153328", "primary-container": "#2C4A3E", "secondary": "#55615B",
    "secondary-container": "#D8E6DD", "tertiary": "#482600", "tertiary-container": "#673900",
    "accent": "#B4690E", "outline": "#727974", "outline-variant": "#C1C8C3",
    "bg": "#F7FAF4", "surface-low": "#F1F5EF", "surface": "#EBEFE9", "card": "#FFFFFF",
    "on-surface": "#181D19", "on-surface-variant": "#414845",
    "on-success-c": "#012016", "on-warning-c": "#4B2800", "on-error-c": "#93000A",
    "success": "#1F6E43", "success-c": "#D6F9E8", "error": "#BA1A1A", "error-c": "#FFDAD6",
    "warning": "#8D4F00", "warning-c": "#FFEEE1", "info": "#153328", "info-c": "#E7F4EC",
}

_FONTS = ("@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@600;700&"
          "family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500&"
          "family=IBM+Plex+Sans+Arabic:wght@400;600;700&display=swap');")

_CSS = """
:root{ %(vars)s }
html, body, .stApp, [data-testid="stAppViewContainer"]{ background:var(--bg) !important; color:var(--on-surface); }
.stApp, .stApp p, .stApp label, .stApp button, .stApp input{ font-family:%(body)s !important; }
.stApp .t-sm, .stApp .t-lg, .stApp .h-lg, .stApp .h-md, .stApp .h-sm{ font-family:%(head)s !important; }
#MainMenu, header[data-testid="stHeader"], footer, [data-testid="stToolbar"], [data-testid="stDecoration"]{ display:none !important; }
.block-container{ max-width:448px !important; padding:16px 20px 150px !important; }
[data-testid="stAppViewContainer"]{ direction:%(dir)s; }
.stApp, .stMarkdown, label, p{ text-align:%(align)s; }
.ico{ display:inline-flex; vertical-align:middle; }
[data-testid="stVerticalBlock"]{ gap:.75rem; }

/* typography */
.h-lg{ font-family:'Plus Jakarta Sans','IBM Plex Sans Arabic',sans-serif; font-size:26px; line-height:32px; font-weight:700; letter-spacing:-.25px; margin:8px 0 4px; }
.h-md{ font-family:'Plus Jakarta Sans','IBM Plex Sans Arabic',sans-serif; font-size:22px; line-height:28px; font-weight:600; letter-spacing:-.15px; margin:8px 0 4px; }
.h-sm{ font-family:'Plus Jakarta Sans','IBM Plex Sans Arabic',sans-serif; font-size:20px; line-height:26px; font-weight:600; margin:4px 0; }
.t-lg{ font-family:'Plus Jakarta Sans','IBM Plex Sans Arabic',sans-serif; font-size:17px; line-height:24px; font-weight:600; margin:8px 0 2px; }
.t-sm{ font-family:'Plus Jakarta Sans','IBM Plex Sans Arabic',sans-serif; font-size:15px; line-height:20px; font-weight:600; margin:4px 0 8px; }
.body-md{ font-size:14px; line-height:20px; color:var(--on-surface-variant); margin:0 0 4px; }
.body-sm{ font-size:12px; line-height:16px; color:var(--on-surface-variant); }
.stApp p.body-md{ font-size:14px; line-height:20px; }
.stApp p.body-sm{ font-size:12px; line-height:16px; }
.meta{ font-family:'JetBrains Mono',monospace; font-size:12px; font-weight:500; letter-spacing:.5px; color:var(--on-surface-variant); }

/* app bar + stepper */
.appbar{ display:flex; align-items:center; gap:8px; padding:4px 0 8px; font-family:'Inter','IBM Plex Sans Arabic',sans-serif; font-weight:600; font-size:13px; letter-spacing:.15px; color:var(--primary); }
.appbar .ico{ color:var(--accent); }
.appbar .step{ margin-inline-start:auto; font-family:'JetBrains Mono','IBM Plex Sans Arabic',monospace; font-size:12px; font-weight:500; color:var(--on-surface-variant); }
.stepper{ display:flex; align-items:flex-start; gap:6px; margin:12px 0 8px; background:var(--card); border:1px solid var(--outline-variant); border-radius:20px; padding:16px 12px; }
.stepper .s{ display:flex; flex-direction:column; align-items:center; gap:4px; flex:0 0 76px; text-align:center; font-size:12px; line-height:16px; font-weight:400; color:var(--on-surface-variant); }
.stepper .dot{ width:28px; height:28px; border-radius:50%%; display:flex; align-items:center; justify-content:center; font-size:13px; font-weight:600;
  background:var(--surface); color:var(--on-surface-variant); border:1px solid var(--outline-variant); font-family:'JetBrains Mono',monospace; }
.stepper .s.active .dot{ background:var(--primary); color:#fff; border-color:var(--primary); }
.stepper .s.active{ color:var(--primary); font-weight:600; }
.stepper .s.done .dot{ background:var(--secondary-container); color:var(--primary); border-color:var(--secondary-container); }
.stepper .bar{ flex:1; height:2px; background:var(--outline-variant); margin-top:14px; }
.stepper .bar.done{ background:var(--primary); }

/* cards / banners / chips */
.card{ background:var(--card); border:1px solid var(--outline-variant); border-radius:16px; padding:16px; margin:4px 0; }
.card.low{ background:var(--surface-low); }
.banner{ border-radius:12px; padding:12px 14px; font-size:14px; line-height:20px; margin:4px 0; border-inline-start:4px solid; }
.banner.info{ background:var(--info-c); color:var(--info); border-color:var(--info); }
.banner.warn{ background:var(--warning-c); color:var(--on-warning-c); border-color:var(--warning); }
.banner.err{ background:var(--error-c); color:var(--on-error-c); border-color:var(--error); }
.banner.ok{ background:var(--success-c); color:var(--on-success-c); border-color:var(--success); }
.chip{ display:inline-block; padding:2px 10px; border-radius:999px; font-size:12px; font-weight:600; line-height:18px; }
.chip.ok{ background:var(--success-c); color:var(--on-success-c); } .chip.skip{ background:var(--surface); color:var(--on-surface-variant); }
.chip.warn{ background:var(--warning-c); color:var(--on-warning-c); } .chip.err{ background:var(--error-c); color:var(--on-error-c); }
.chip.info{ background:var(--info-c); color:var(--info); }
.row{ display:flex; align-items:center; justify-content:space-between; gap:12px; padding:10px 0; border-bottom:1px solid var(--surface); }
.row:last-child{ border-bottom:0; }
.err-text{ color:var(--error); font-size:12px; margin-top:4px; }
.badge-mock{ display:inline-block; background:var(--warning-c); color:var(--on-warning-c); border:1px solid var(--warning); border-radius:6px; padding:2px 8px; font-family:'JetBrains Mono',monospace; font-size:11px; font-weight:500; letter-spacing:.6px; }
.upload{ border:2px dashed var(--outline-variant); border-radius:16px; background:var(--card); padding:28px 16px; text-align:center; }
.upload .ico{ color:var(--accent); }
.mono{ font-family:'JetBrains Mono',monospace; font-size:12px; }

/* buttons (48px touch targets) */
.stButton > button, [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-tertiary"]{
  min-height:48px; border-radius:9999px; font-weight:600; font-size:15px; }
[data-testid="stBaseButton-primary"]{ background:var(--primary) !important; border:1px solid var(--primary) !important; color:#fff !important; }
[data-testid="stBaseButton-primary"]:hover{ background:var(--primary-container) !important; }
[data-testid="stBaseButton-secondary"]{ background:var(--card) !important; border:1px solid var(--outline) !important; color:var(--primary) !important; }
[data-testid="stBaseButton-secondary"]:hover{ background:var(--secondary-container) !important; }
[data-testid="stBaseButton-tertiary"]{ color:var(--on-surface-variant) !important; background:transparent !important; border:0 !important; }

/* bottom dock: Back / Skip / Next */
.st-key-dock{ position:fixed; bottom:0; left:50%%; transform:translateX(-50%%); width:min(448px,100%%); z-index:999;
  background:var(--bg); border-top:1px solid var(--outline-variant); padding:16px 20px 20px; direction:%(dir)s; box-sizing:border-box; }

[class*="st-key-dock_back"] button p::before{ content:"%(arrow_back)s"; margin-inline-end:6px; }
[class*="st-key-dock_next"] button p::after{ content:"%(arrow_fwd)s"; margin-inline-start:6px; }
.st-key-dock{ box-shadow:0 -1px 3px rgba(24,29,25,.06); }

/* section / question cards (Figma: white, r=20, outline-variant stroke, shadow-sm) */
[class*="st-key-card_"]{ background:var(--card); border:1px solid var(--outline-variant); border-radius:20px; padding:16px; box-shadow:0 1px 2px rgba(24,29,25,.06); }
[class*="st-key-card_"] .t-lg:first-child{ margin-top:0; }

/* keep column rows horizontal on phones (Streamlit stacks them by default) */
[data-testid="stHorizontalBlock"]{ flex-direction:row !important; flex-wrap:nowrap !important; gap:.5rem; }
[data-testid="stColumn"]{ min-width:0 !important; }
.upload p, .upload div{ text-align:center !important; }
.upload{ margin-bottom:4px; }

/* language switch */

/* question controls rendered as 48px+ cards */
[class*="st-key-q_"] [data-testid="stElementContainer"], [class*="st-key-q_"] [data-testid="stRadio"]{ width:100%% !important; }
[class*="st-key-q_"] [data-testid="stRadioGroup"], [class*="st-key-q_"] div[role="radiogroup"]{ gap:8px; width:100%%; }
[class*="st-key-q_"] [data-testid="stRadioGroup"] > div{ width:100%%; }
[class*="st-key-q_"] [data-testid="stRadioOption"], [class*="st-key-q_"] div[role="radiogroup"] > label, [class*="st-key-q_"] [data-testid="stCheckbox"] label{
  background:var(--surface-low); border:1px solid var(--outline-variant); border-radius:16px; padding:12px 14px; min-height:48px; width:100%%; margin:0; align-items:center; }
[class*="st-key-q_"] [data-testid="stRadioOption"]:has(input:checked), [class*="st-key-q_"] div[role="radiogroup"] > label:has(input:checked), [class*="st-key-q_"] [data-testid="stCheckbox"] label:has(input:checked){
  border:2px solid var(--primary); background:var(--info-c); padding:11px 13px; }
[class*="st-key-q_"] [data-testid="stCheckbox"]{ margin-bottom:-4px; }
[data-testid="stSelectbox"] > div > div{ min-height:48px; border-radius:16px; background:var(--surface-low); border-color:var(--outline-variant); }
[data-testid="stSelectbox"] [data-baseweb="select"] > div{ padding-inline-end:40px; }
[data-testid="stExpander"]{ background:var(--card); border:1px solid var(--outline-variant); border-radius:16px; }
[data-testid="stExpander"] summary{ min-height:52px; font-weight:600; }
.q-block{ margin-top:6px; }
img{ border-radius:12px; }
.leaf-result{ display:flex; align-items:center; justify-content:space-between; gap:16px; }
.leaf-result .leaf-thumbnail{ width:clamp(64px,18vw,88px); height:clamp(64px,18vw,88px); object-fit:contain; background:var(--surface-low); flex:none; }
"""


def inject(lang: str) -> None:
    rtl = lang == "ar"
    body = "'IBM Plex Sans Arabic','Inter',sans-serif" if rtl else "'Inter','IBM Plex Sans Arabic',sans-serif"
    css = _CSS % {
        "vars": ";".join(f"--{k}:{v}" for k, v in TOKENS.items()),
        "body": body, "dir": "rtl" if rtl else "ltr", "align": "right" if rtl else "left",
        "head": "'Plus Jakarta Sans','IBM Plex Sans Arabic',sans-serif" if not rtl else "'IBM Plex Sans Arabic','Plus Jakarta Sans',sans-serif",
        "arrow_back": "→" if rtl else "←", "arrow_fwd": "←" if rtl else "→",
    }
    st.markdown(f"<style>{_FONTS}{css}</style>", unsafe_allow_html=True)
