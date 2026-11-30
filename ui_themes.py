"""
ui_themes.py - visual layer for the Solar Collector Dashboard
=============================================================
Five complete LIGHT designs.  Each theme provides
  * design tokens (colours, radius, shadow, fonts)
  * collector / series colours used by every Plotly chart
  * a block of extra CSS that gives the design its own personality
  * a hero banner

app.py calls   theme_css(theme) , plotly_style(fig, theme) , hero_html(theme)
"""
from __future__ import annotations

SUN_SVG = (
    '<svg viewBox="0 0 48 48" width="100%" height="100%" fill="none" stroke="currentColor" '
    'stroke-width="3" stroke-linecap="round" aria-hidden="true"><circle cx="24" cy="24" r="8" '
    'fill="currentColor" fill-opacity=".18"/>'
    + "".join(
        f'<line x1="24" y1="{y1}" x2="24" y2="{y2}" transform="rotate({a} 24 24)"/>'
        for a in range(0, 360, 45) for y1, y2 in [(6, 11)]
    )
    + "</svg>"
)

EXTRA_PALETTE = ["#14B8A6", "#EC4899", "#64748B", "#84CC16", "#06B6D4", "#A16207", "#0EA5E9", "#F43F5E"]

THEMES: dict[int, dict] = {
    # ------------------------------------------------------------------ 1
    1: dict(
        name="Daylight", tagline="Clean, crisp and clinical - a modern analytics workspace",
        fonts="family=Inter:wght@400;500;600;700;800",
        body="'Inter', system-ui, sans-serif", head="'Inter', system-ui, sans-serif", mono="'JetBrains Mono', monospace",
        app_bg="#F5F7FB", surface="#FFFFFF", surface_alt="#F1F5F9", border="#E3E8F0",
        text="#0F1B2D", muted="#64748B", accent="#2563EB", accent_soft="#E8F0FE", accent_text="#FFFFFF",
        sidebar_bg="#FFFFFF", sidebar_text="#0F1B2D", input_bg="#FFFFFF",
        radius="14px", shadow="0 1px 2px rgba(15,27,45,.04), 0 8px 24px rgba(15,27,45,.06)",
        circ="#F2663B", flat="#2563EB", tin="#10B981", amb="#F59E0B", flux="#8B5CF6",
        grid="#EDF1F7", plot_bg="rgba(0,0,0,0)",
        extra="""
.hero{display:flex;align-items:center;gap:20px;padding:22px 26px;background:var(--surface);border:1px solid var(--border);
      border-radius:var(--radius);box-shadow:var(--shadow);position:relative;overflow:hidden;margin-bottom:18px}
.hero::after{content:"";position:absolute;right:-60px;top:-80px;width:260px;height:260px;border-radius:50%;
      background:radial-gradient(circle,rgba(245,158,11,.22),rgba(245,158,11,0) 70%)}
.hero-badge{width:60px;height:60px;border-radius:16px;background:linear-gradient(135deg,#FDE68A,#F59E0B);color:#7C2D12;padding:12px;flex:none}
.hero-title{font-size:1.85rem;font-weight:800;letter-spacing:-.02em;margin:0;line-height:1.15}
.hero-eyebrow{font-size:.72rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--accent)}
.hero-sub{margin:4px 0 0;color:var(--muted);font-size:.92rem}
.hero-chips{margin-left:auto;display:flex;gap:8px;flex-wrap:wrap;z-index:1}
.chip{display:inline-flex;align-items:center;gap:7px;padding:6px 12px;border-radius:999px;background:var(--surface-alt);
      border:1px solid var(--border);font-size:.78rem;font-weight:600}
.chip i{width:10px;height:10px;border-radius:50%;display:inline-block}
.stApp h3{font-size:1.15rem;font-weight:700;letter-spacing:-.01em;padding-left:12px;border-left:4px solid var(--accent);margin-top:.6rem}
""",
    ),
    # ------------------------------------------------------------------ 2
    2: dict(
        name="Sunrise", tagline="Warm cream paper, golden hour accents and a soft serif voice",
        fonts="family=DM+Sans:wght@400;500;600;700&family=Fraunces:opsz,wght@9..144,500;9..144,700;9..144,800",
        body="'DM Sans', system-ui, sans-serif", head="'Fraunces', Georgia, serif", mono="'DM Mono', monospace",
        app_bg="linear-gradient(180deg,#FFF6E8 0%,#FFFAF3 38%,#FFFDF9 100%)",
        surface="#FFFFFF", surface_alt="#FFF4E3", border="#F2E1C8",
        text="#3A2416", muted="#8A6F5A", accent="#E8590C", accent_soft="#FFE9D6", accent_text="#FFFFFF",
        sidebar_bg="#FFF1DC", sidebar_text="#3A2416", input_bg="#FFFFFF",
        radius="22px", shadow="0 2px 4px rgba(120,70,20,.05), 0 14px 32px rgba(190,110,30,.10)",
        circ="#E8590C", flat="#0E7C86", tin="#5FA55A", amb="#F2A93B", flux="#B5446E",
        grid="#F6EBDA", plot_bg="rgba(0,0,0,0)",
        extra="""
.hero{display:flex;align-items:center;gap:24px;padding:34px 38px;border-radius:28px;position:relative;overflow:hidden;margin-bottom:22px;
      background:radial-gradient(circle at 92% 20%,#FFD27A 0,rgba(255,210,122,0) 42%),linear-gradient(120deg,#FFE3C2 0%,#FFD0A8 55%,#FFC09A 100%);
      box-shadow:var(--shadow);color:#4A2A12}
.hero::before{content:"";position:absolute;right:-70px;top:-70px;width:280px;height:280px;border-radius:50%;
      background:radial-gradient(circle,#FFF3C4 0,#FFE08A 40%,rgba(255,200,90,0) 70%);opacity:.9}
.hero-badge{width:68px;height:68px;border-radius:50%;background:#FFF8EC;color:#E8590C;padding:13px;flex:none;box-shadow:0 6px 18px rgba(232,89,12,.25);z-index:1}
.hero-title{font-family:var(--head);font-size:2.35rem;font-weight:800;letter-spacing:-.02em;margin:0;line-height:1.1}
.hero-eyebrow{font-size:.74rem;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#B34200}
.hero-sub{margin:6px 0 0;color:#6B4426;font-size:.98rem;max-width:620px}
.hero-chips{margin-left:auto;display:flex;gap:8px;flex-wrap:wrap;z-index:1}
.chip{display:inline-flex;align-items:center;gap:7px;padding:7px 14px;border-radius:999px;background:rgba(255,255,255,.72);
      font-size:.8rem;font-weight:600;color:#4A2A12}
.chip i{width:10px;height:10px;border-radius:50%;display:inline-block}
.stTabs [data-baseweb="tab-list"],.stTabs [role="tablist"]{border-bottom:none;background:#FFF1DC;padding:6px;border-radius:999px;width:fit-content;gap:4px}
.stTabs [data-baseweb="tab"],.stTabs [data-testid="stTab"]{border-radius:999px !important;height:38px !important}
.stTabs [aria-selected="true"],.stTabs [data-testid="stTab"][data-selected="true"]{background:#fff !important;color:var(--accent) !important;box-shadow:0 2px 8px rgba(190,110,30,.18)}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"],.stTabs [data-testid="stTab"]>div:not([data-testid="stMarkdownContainer"]),.stTabs [role="tablist"]::after{display:none !important}
.stApp h3{font-family:var(--head);font-size:1.45rem;font-weight:700}
.kpi::before{left:0;right:0;top:0;bottom:auto;width:auto;height:6px}
.kpi-ico{border-radius:50% !important}
""",
    ),
    # ------------------------------------------------------------------ 3
    3: dict(
        name="Editorial", tagline="Paper-white lab notebook: hairlines, serif headlines, mono data",
        fonts="family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500;600&family=Newsreader:opsz,wght@6..72,500;6..72,600;6..72,700",
        body="'IBM Plex Sans', system-ui, sans-serif", head="'Newsreader', Georgia, serif", mono="'IBM Plex Mono', monospace",
        app_bg="#FBFAF7", surface="#FFFFFF", surface_alt="#F4F2EC", border="#DAD6CB",
        text="#161616", muted="#6B675F", accent="#D6361F", accent_soft="#FBE7E3", accent_text="#FFFFFF",
        sidebar_bg="#F4F2EC", sidebar_text="#161616", input_bg="#FFFFFF",
        radius="3px", shadow="none",
        circ="#D6361F", flat="#1D3557", tin="#2A9D8F", amb="#E9A23B", flux="#6D597A",
        grid="#EEEBE3", plot_bg="rgba(0,0,0,0)",
        extra="""
.hero{padding:10px 0 20px;margin-bottom:22px;border-bottom:2px solid var(--text);position:relative;display:block}
.hero-badge{position:absolute;right:0;top:8px;width:54px;height:54px;color:var(--accent);flex:none}
.hero-eyebrow{font-family:var(--mono);font-size:.74rem;letter-spacing:.08em;text-transform:uppercase;color:var(--accent);font-weight:600}
.hero-title{font-family:var(--head);font-size:3.1rem;font-weight:600;letter-spacing:-.025em;margin:4px 0 0;line-height:1.05;max-width:900px}
.hero-sub{margin:10px 0 0;color:var(--muted);font-size:1rem;max-width:700px}
.hero-chips{display:flex;gap:18px;flex-wrap:wrap;margin-top:16px}
.chip{display:inline-flex;align-items:center;gap:8px;font-family:var(--mono);font-size:.76rem;text-transform:uppercase;letter-spacing:.05em}
.chip i{width:18px;height:3px;display:inline-block}
.stApp h3{font-family:var(--head);font-size:1.5rem;font-weight:600;border-bottom:1px solid var(--text);padding-bottom:6px}
.stTabs [data-baseweb="tab"],.stTabs [data-testid="stTab"]{font-family:var(--mono);font-size:.8rem !important;text-transform:uppercase;letter-spacing:.04em}
.stTabs [data-baseweb="tab-list"],.stTabs [role="tablist"]{border-bottom:1px solid var(--text)}
.stTabs [role="tablist"]::after{background:var(--text) !important}
.kpi{border-radius:0 !important;border:none !important;border-top:3px solid var(--text) !important;background:transparent !important;padding:12px 4px 8px !important}
.kpi::before{display:none}
.kpi-v{font-family:var(--mono);font-weight:500 !important;letter-spacing:-.03em}
.kpi-ico{display:none !important}
[data-testid="stPlotlyChart"]{background:#fff !important}
""",
    ),
    # ------------------------------------------------------------------ 4
    4: dict(
        name="Aurora Glass", tagline="Frosted glass panels floating over a pastel aurora gradient",
        fonts="family=Plus+Jakarta+Sans:wght@400;500;600;700;800",
        body="'Plus Jakarta Sans', system-ui, sans-serif", head="'Plus Jakarta Sans', system-ui, sans-serif", mono="'JetBrains Mono', monospace",
        app_bg=("radial-gradient(900px 500px at 8% -5%,#FFD9E8 0,rgba(255,217,232,0) 60%),"
                "radial-gradient(900px 600px at 95% 5%,#D9D2FF 0,rgba(217,210,255,0) 60%),"
                "radial-gradient(800px 600px at 60% 105%,#CFF5EA 0,rgba(207,245,234,0) 60%),#F6F4FF"),
        surface="rgba(255,255,255,.62)", surface_alt="rgba(255,255,255,.55)", border="rgba(255,255,255,.9)",
        text="#241B4B", muted="#6E6896", accent="#7C3AED", accent_soft="rgba(124,58,237,.12)", accent_text="#FFFFFF",
        sidebar_bg="rgba(255,255,255,.5)", sidebar_text="#241B4B", input_bg="rgba(255,255,255,.75)",
        radius="22px", shadow="0 10px 36px rgba(124,58,237,.12), inset 0 1px 0 rgba(255,255,255,.9)",
        circ="#F43F5E", flat="#7C3AED", tin="#14B8A6", amb="#FB923C", flux="#3B82F6",
        grid="rgba(124,58,237,.08)", plot_bg="rgba(0,0,0,0)",
        extra="""
[data-testid="stAppViewContainer"]{background-attachment:fixed}
.hero{display:flex;align-items:center;gap:22px;padding:26px 30px;border-radius:28px;margin-bottom:20px;
      background:linear-gradient(120deg,rgba(255,255,255,.75),rgba(255,255,255,.45));border:1px solid #fff;
      box-shadow:var(--shadow);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px)}
.hero-badge{width:64px;height:64px;border-radius:20px;background:linear-gradient(135deg,#F43F5E,#7C3AED);color:#fff;padding:14px;flex:none;
      box-shadow:0 10px 24px rgba(124,58,237,.35)}
.hero-title{font-size:2.1rem;font-weight:800;letter-spacing:-.03em;margin:0;line-height:1.1;
      background:linear-gradient(90deg,#F43F5E,#7C3AED 60%,#3B82F6);-webkit-background-clip:text;background-clip:text;color:transparent}
.hero-eyebrow{font-size:.72rem;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.hero-sub{margin:4px 0 0;color:var(--muted);font-size:.93rem}
.hero-chips{margin-left:auto;display:flex;gap:8px;flex-wrap:wrap}
.chip{display:inline-flex;align-items:center;gap:7px;padding:7px 13px;border-radius:999px;background:rgba(255,255,255,.7);
      border:1px solid #fff;font-size:.78rem;font-weight:600;box-shadow:0 2px 8px rgba(124,58,237,.08)}
.chip i{width:10px;height:10px;border-radius:50%;display:inline-block}
.stTabs [data-baseweb="tab-list"],.stTabs [role="tablist"]{border-bottom:none;gap:6px;flex-wrap:wrap}
.stTabs [data-baseweb="tab"],.stTabs [data-testid="stTab"]{background:rgba(255,255,255,.5);border:1px solid rgba(255,255,255,.9);border-radius:14px !important;height:40px !important}
.stTabs [aria-selected="true"],.stTabs [data-testid="stTab"][data-selected="true"]{background:linear-gradient(135deg,#7C3AED,#A855F7) !important;color:#fff !important;box-shadow:0 8px 20px rgba(124,58,237,.35)}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"],.stTabs [data-testid="stTab"]>div:not([data-testid="stMarkdownContainer"]),.stTabs [role="tablist"]::after{display:none !important}
[data-testid="stPlotlyChart"],.kpi,[data-testid="stExpander"],[data-testid="stVerticalBlockBorderWrapper"]{backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px)}
.kpi::before{display:none}
.kpi::after{content:"";position:absolute;right:-30px;bottom:-30px;width:110px;height:110px;border-radius:50%;
      background:radial-gradient(circle,var(--kc),transparent 70%);opacity:.25}
.stApp h3{font-weight:800;letter-spacing:-.02em}
""",
    ),
    # ------------------------------------------------------------------ 5
    5: dict(
        name="Eco Fresh", tagline="Soft sage canvas with a deep forest sidebar - sustainable-energy feel",
        fonts="family=Manrope:wght@400;500;600;700;800",
        body="'Manrope', system-ui, sans-serif", head="'Manrope', system-ui, sans-serif", mono="'JetBrains Mono', monospace",
        app_bg="#F2F6F1", surface="#FFFFFF", surface_alt="#E8F0E6", border="#DBE6D8",
        text="#14281D", muted="#5E7A68", accent="#1F8A5B", accent_soft="#E1F3E8", accent_text="#FFFFFF",
        sidebar_bg="linear-gradient(180deg,#0F3D2E 0%,#0B2F24 100%)", sidebar_text="#E6F4EC", input_bg="#fff",
        radius="18px", shadow="0 1px 2px rgba(20,60,40,.05), 0 10px 26px rgba(20,60,40,.07)",
        circ="#EA7A1A", flat="#0F766E", tin="#3B82F6", amb="#F5B82E", flux="#9B5DE5",
        grid="#EBF1E9", plot_bg="rgba(0,0,0,0)",
        extra="""
.hero{display:flex;align-items:center;gap:22px;padding:28px 32px;border-radius:24px;margin-bottom:20px;position:relative;overflow:hidden;
      background:linear-gradient(120deg,#0F3D2E 0%,#17644A 60%,#1F8A5B 100%);color:#fff;box-shadow:var(--shadow)}
.hero::after{content:"";position:absolute;right:-40px;top:-60px;width:300px;height:300px;border-radius:50%;
      background:radial-gradient(circle,rgba(255,214,102,.55),rgba(255,214,102,0) 68%)}
.hero-badge{width:62px;height:62px;border-radius:18px;background:rgba(255,255,255,.14);color:#FFD666;padding:12px;flex:none;border:1px solid rgba(255,255,255,.25);z-index:1}
.hero-title{font-size:2rem;font-weight:800;letter-spacing:-.025em;margin:0;line-height:1.12;color:#fff}
.hero-eyebrow{font-size:.72rem;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#A8E6C3}
.hero-sub{margin:4px 0 0;color:#CDEBDA;font-size:.93rem}
.hero-chips{margin-left:auto;display:flex;gap:8px;flex-wrap:wrap;z-index:1}
.chip{display:inline-flex;align-items:center;gap:7px;padding:6px 13px;border-radius:999px;background:rgba(255,255,255,.15);
      border:1px solid rgba(255,255,255,.25);font-size:.78rem;font-weight:600;color:#fff}
.chip i{width:10px;height:10px;border-radius:50%;display:inline-block;box-shadow:0 0 0 2px rgba(255,255,255,.7)}
[data-testid="stSidebar"] *{color:var(--sidebar-text)}
[data-testid="stSidebar"] [data-testid="stSliderThumbValue"],[data-testid="stSidebar"] [data-testid="stSliderThumbValue"] p{color:#FFD666 !important}
[data-testid="stSidebar"] [data-baseweb="select"] *,[data-testid="stSidebar"] input,[data-testid="stSidebar"] [data-testid="stSelectbox"] *{color:#14281D !important}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]{background:rgba(255,255,255,.08);border:1px dashed rgba(255,255,255,.35)}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button{background:#fff;color:#14281D !important}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button *{color:#14281D !important}
[data-testid="stSidebar"] [data-testid="stAlertContainer"],[data-testid="stSidebar"] [data-testid="stAlert"]{background:rgba(255,255,255,.12) !important;border:1px solid rgba(255,255,255,.22)}
[data-testid="stSidebar"] [data-testid="stAlert"] *{color:#fff !important}
.stTabs [data-baseweb="tab-list"],.stTabs [role="tablist"]{border-bottom:none;gap:6px;flex-wrap:wrap}
.stTabs [data-baseweb="tab"],.stTabs [data-testid="stTab"]{background:#fff;border:1px solid var(--border);border-radius:12px !important;height:40px !important}
.stTabs [aria-selected="true"],.stTabs [data-testid="stTab"][data-selected="true"]{background:var(--accent) !important;color:#fff !important;border-color:var(--accent)}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"],.stTabs [data-testid="stTab"]>div:not([data-testid="stMarkdownContainer"]),.stTabs [role="tablist"]::after{display:none !important}
.kpi::before{left:0;right:0;top:auto;bottom:0;width:auto;height:5px}
.stApp h3{font-weight:800;letter-spacing:-.02em;color:#0F3D2E}
""",
    ),
}

# ----------------------------------------------------------------------------------------------
BASE_CSS = """
html,body,.stApp,[data-testid="stMarkdownContainer"],.stMarkdown,p,label,li,button,input,textarea,h1,h2,h3,h4,
[data-testid="stCaptionContainer"],[data-baseweb="tab"],[data-baseweb="select"],[data-baseweb="input"]{font-family:var(--body)}
.stApp,[data-testid="stAppViewContainer"]{background:var(--app-bg) !important;color:var(--text)}
[data-testid="stHeader"]{background:transparent !important}
[data-testid="stMainBlockContainer"],.block-container{padding-top:2.2rem !important;max-width:1520px}
.stApp h1,.stApp h2,.stApp h3,.stApp h4{color:var(--text);font-family:var(--head)}
.stApp p,.stApp label,.stApp li{color:var(--text)}
.stApp h3{line-height:1.3 !important}
[data-testid="stCaptionContainer"],.stApp small{color:var(--muted) !important}
hr{border-color:var(--border) !important}

/* sidebar */
[data-testid="stSidebar"]{background:var(--sidebar-bg) !important;border-right:1px solid var(--border)}
[data-testid="stSidebar"] h2{font-size:.78rem !important;font-weight:700;letter-spacing:.1em;text-transform:uppercase;opacity:.85;margin-top:.6rem}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,[data-testid="stSidebar"] span{color:var(--sidebar-text)}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{color:var(--sidebar-text) !important;opacity:.8}

/* tabs */
.stTabs [role="tablist"]{gap:6px}
.stTabs [data-testid="stTab"],.stTabs [data-baseweb="tab"],.stTabs [data-testid="stTab"]{height:44px !important;padding:0 16px !important;color:var(--muted);font-weight:600}
.stTabs [data-testid="stTab"] p,.stTabs [data-baseweb="tab"] p{color:inherit !important;font-weight:600}
.stTabs [data-testid="stTab"][data-selected="true"],.stTabs [aria-selected="true"]{color:var(--accent) !important}
.stTabs [data-testid="stTab"]>div:not([data-testid="stMarkdownContainer"]),.stTabs [data-baseweb="tab-highlight"]{background:var(--accent) !important;height:3px !important;border-radius:3px}

/* inputs */
[data-baseweb="select"]>div,[data-baseweb="input"],[data-baseweb="base-input"]{
   background:var(--input-bg) !important;border-color:var(--border) !important;border-radius:calc(var(--radius)*.7) !important}
[data-baseweb="tag"],[data-tag]{background:var(--accent) !important;border-radius:999px !important;color:var(--accent-text) !important}
[data-baseweb="tag"] span,[data-tag] span{color:var(--accent-text) !important}
[data-testid="stSlider"] div[style*="touch-action"][style*="relative"]>div:first-child{filter:hue-rotate(var(--hue))}
[data-testid="stSlider"] div[style*="touch-action"][style*="relative"]>div:nth-child(2),[data-testid="stSlider"] [role="slider"]{
   background:var(--accent) !important;box-shadow:0 0 0 4px var(--accent-soft)}
[data-testid="stSliderThumbValue"]{color:var(--accent) !important;font-weight:700}
[data-testid="stSliderThumbValue"] p{color:var(--accent) !important;font-weight:700}
[data-testid="stRadioOption"][data-selected="true"]>div>div:first-child{background:var(--accent) !important;border-color:var(--accent) !important}
[data-testid="stCheckbox"] label[data-selected="true"]{filter:hue-rotate(var(--hue))}
[data-testid="stAlertContainer"]{border-radius:calc(var(--radius)*.8)}
[data-testid="stAlert"]{border-radius:calc(var(--radius)*.8)}
.stDownloadButton button,.stButton button{border-radius:calc(var(--radius)*.7);border:1px solid var(--border);background:var(--surface);
   color:var(--text);font-weight:600;transition:all .15s}
.stDownloadButton button:hover,.stButton button:hover{border-color:var(--accent);color:var(--accent);transform:translateY(-1px)}

/* cards */
[data-testid="stPlotlyChart"]{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);
   padding:12px 10px 4px;box-shadow:var(--shadow)}
[data-testid="stExpander"]{background:var(--surface);border:1px solid var(--border) !important;border-radius:var(--radius) !important;box-shadow:var(--shadow)}
[data-testid="stExpander"] summary{font-weight:600}
[data-testid="stDataFrame"]{border:1px solid var(--border);border-radius:calc(var(--radius)*.7);overflow:hidden}
.builder-card{display:none}

/* KPI cards */
.kpi{position:relative;padding:16px 18px 14px 20px;border-radius:var(--radius);background:var(--surface);border:1px solid var(--border);
   box-shadow:var(--shadow);min-height:128px;overflow:hidden;margin-bottom:10px;transition:transform .15s}
.kpi:hover{transform:translateY(-2px)}
.kpi::before{content:"";position:absolute;left:0;top:0;bottom:0;width:5px;background:var(--kc)}
.kpi-top{display:flex;align-items:center;gap:9px;margin-bottom:8px}
.kpi-ico{width:28px;height:28px;border-radius:9px;display:inline-flex;align-items:center;justify-content:center;font-size:.95rem;
   background:color-mix(in srgb,var(--kc) 16%,transparent)}
.kpi-t{font-size:.7rem;color:var(--muted);text-transform:uppercase;letter-spacing:.07em;font-weight:700;line-height:1.25}
.kpi-v{font-size:1.55rem;font-weight:800;line-height:1.3;color:var(--text);letter-spacing:-.02em}
.kpi-s{font-size:.78rem;color:var(--muted)}
.kpi-v small{font-size:.75rem;color:var(--muted);font-weight:500;margin:0 5px}
.ctx{display:flex;flex-wrap:wrap;gap:8px;margin:2px 0 6px}
.ctx span{font-family:var(--mono);font-size:.74rem;padding:4px 10px;border:1px solid var(--border);border-radius:var(--radius);background:var(--surface);color:var(--muted)}
.ctx b{color:var(--text);font-weight:600}
[data-testid="stSidebar"] [data-testid="stExpander"]{box-shadow:none}
.design-note{font-size:.78rem;color:var(--muted);line-height:1.4;margin:-6px 0 8px}
"""


def _root(t: dict) -> str:
    return (
        ":root{"
        f"--app-bg:{t['app_bg']};--surface:{t['surface']};--surface-alt:{t['surface_alt']};--border:{t['border']};"
        f"--text:{t['text']};--muted:{t['muted']};--accent:{t['accent']};--accent-soft:{t['accent_soft']};"
        f"--accent-text:{t['accent_text']};--sidebar-bg:{t['sidebar_bg']};--sidebar-text:{t['sidebar_text']};"
        f"--input-bg:{t['input_bg']};--radius:{t['radius']};--shadow:{t['shadow']};"
        f"--body:{t['body']};--head:{t['head']};--mono:{t['mono']};--hue:{hue_shift(t['accent'])}deg;"
        "}"
    )


def hue_shift(accent: str, primary: str = "#2563EB") -> int:
    """Degrees to rotate Streamlit's built-in primary colour (config.toml) onto this theme's accent."""
    import colorsys
    def hue(h):
        h = h.lstrip("#")
        return colorsys.rgb_to_hls(*(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))[0] * 360
    return int(round(hue(accent) - hue(primary)))


def theme_css(t: dict) -> str:
    return (
        "<style>"
        f"@import url('https://fonts.googleapis.com/css2?{t['fonts']}&display=swap');"
        f"{_root(t)}{BASE_CSS}{t['extra']}"
        "</style>"
    )


def palette(t: dict) -> list[str]:
    return [t["circ"], t["flat"], t["tin"], t["amb"], t["flux"]] + EXTRA_PALETTE


def darker(hex_color: str, f: float = 0.72) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#{:02x}{:02x}{:02x}".format(int(r * f), int(g * f), int(b * f))


def plotly_style(fig, t: dict):
    """Apply the theme to ANY plotly figure (fonts, transparent canvas, grid, hover label, legend)."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor=t["plot_bg"],
        font=dict(family=t["body"].replace("'", ""), color=t["text"], size=12),
        colorway=palette(t),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=t["border"], font=dict(color="#111", family=t["body"].replace("'", ""))),
        legend=dict(font=dict(size=11, color=t["text"]), bgcolor="rgba(0,0,0,0)", orientation="h",
                    yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=8, r=12, t=86, b=64),
        title_font=dict(color=t["text"], family=t["head"].replace("'", ""), size=15),
        title_x=0.01, title_xanchor="left", title_y=0.97, title_yanchor="top",
    )
    fig.update_xaxes(gridcolor=t["grid"], linecolor=t["border"], zerolinecolor=t["border"],
                     tickfont=dict(color=t["muted"]), title_font=dict(color=t["muted"], size=12))
    fig.update_yaxes(gridcolor=t["grid"], linecolor=t["border"], zerolinecolor=t["border"],
                     tickfont=dict(color=t["muted"]), title_font=dict(color=t["muted"], size=12))
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)
    fig.update_annotations(font=dict(color=t["text"], size=13))
    return fig


def hero_html(t: dict, n: int, source: str = "") -> str:
    chips = (
        f'<span class="chip"><i style="background:{t["circ"]}"></i>Circular</span>'
        f'<span class="chip"><i style="background:{t["flat"]}"></i>Flat</span>'
            )
    return (
        '<div class="hero"><div class="hero-badge">' + SUN_SVG + '</div>'
        '<div><div class="hero-eyebrow">Open-loop experiment &middot; Circular vs Flat</div>'
        '<div class="hero-title">Solar Collector Performance Dashboard</div>'
        '<div class="hero-sub">Circular vs Flat collector: outlet temperature, useful heat, efficiency and pressure drop.</div></div>'
        f'<div class="hero-chips">{chips}</div></div>'
    )
