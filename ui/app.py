import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from main import compile_source  # noqa: E402

st.set_page_config(
    page_title="UparSe Compiler Studio v1.1",
    page_icon="U",
    layout="wide",
    initial_sidebar_state="expanded",
)
# Theme / styling
st.markdown(
    """
    <style>
        :root {
            --bg: #080d19; --panel: #101a2b; --panel-2: #152238;
            --line: #263852; --text: #edf3fb; --muted: #9aabc4;
            --accent: #8b7cff; --accent-2: #38d6c5;
            --ok: #45d99a; --err: #ff7188;
        }
        html, body, [data-testid="stAppViewContainer"] {
            background: #080d19; color: var(--text);
        }
        [data-testid="stHeader"] { background: rgba(8,13,25,.88); }
        .block-container { max-width: 1500px; padding: 1.8rem 2.4rem 3rem; }
        h1, h2, h3, h4, p, label { color: var(--text); }
        h1 { letter-spacing: -.035em; }
        h2, h3 { letter-spacing: -.02em; }

        .uparse-header {
            position: relative; overflow: hidden;
            background: radial-gradient(circle at 88% 10%, rgba(56,214,197,.13), transparent 28%),
                        linear-gradient(115deg, #151e3b 0%, #172744 58%, #102d38 100%);
            border: 1px solid #2b3c5b; border-radius: 22px;
            padding: 1.55rem 1.8rem; margin: .2rem 0 1.45rem;
            box-shadow: 0 20px 55px rgba(0,0,0,.28);
        }
        .uparse-title {
            font-size: clamp(1.8rem, 3vw, 2.65rem); line-height: 1.15;
            font-weight: 850; letter-spacing: .015em; color: #f4f7ff; margin: 0;
        }
        .uparse-title span { color: var(--accent-2); }
        .uparse-sub { color: #a9bad3; font-size: .91rem; margin-top: .55rem; line-height: 1.6; }
        .uparse-badge {
            display: inline-block; background: rgba(139,124,255,.16);
            border: 1px solid rgba(139,124,255,.5); color: #d5ceff;
            border-radius: 999px; padding: .22rem .72rem; font-size: .72rem;
            font-weight: 800; letter-spacing: .08em; margin-left: .55rem; vertical-align: middle;
        }

        [data-testid="stVerticalBlockBorderWrapper"] {
            background: linear-gradient(180deg, rgba(18,29,48,.96), rgba(13,22,38,.96));
            border: 1px solid #293b57 !important; border-radius: 17px !important;
            box-shadow: 0 12px 30px rgba(0,0,0,.16);
        }
        [data-testid="stVerticalBlockBorderWrapper"] > div { border-radius: 17px; }
        .uparse-card h3 {
            margin: 0 0 .75rem; font-size: .95rem; letter-spacing: .09em;
            text-transform: uppercase; color: var(--accent-2);
        }
        [data-testid="stSubheader"] { font-weight: 750; letter-spacing: -.02em; }

        .pipeline { display: flex; flex-wrap: wrap; gap: .48rem; margin: .35rem 0 1rem; }
        .phase {
            background: #17243a; border: 1px solid #30435f; border-radius: 9px;
            padding: .43rem .72rem; font-size: .72rem; font-weight: 800;
            letter-spacing: .055em; color: #aab9cf;
        }
        .phase.done { background: rgba(69,217,154,.11); border-color: rgba(69,217,154,.48); color: #61e5aa; }
        .phase.off { background: rgba(154,171,196,.07); color: #71839e; border-color: #2a3850; }
        .status-ok, .status-wait { border-radius: 11px; padding: .72rem .9rem; font-size: .88rem; font-weight: 750; }
        .status-ok { background: rgba(69,217,154,.10); border: 1px solid rgba(69,217,154,.42); color: #61e5aa; }
        .status-wait { background: rgba(139,156,183,.08); border: 1px solid #2c3d58; color: #aab9cf; }

        div[data-testid="stCodeBlock"] pre {
            font-family: "Cascadia Code", "Consolas", monospace !important;
            font-size: .86rem !important; line-height: 1.65 !important;
            background: #090f1c !important; border: 1px solid #2a3b56;
            border-radius: 12px !important; padding: 1rem !important;
        }
        .stTextArea textarea, .stTextInput input {
            font-family: "Cascadia Code", "Consolas", monospace !important;
            font-size: .88rem !important; line-height: 1.6 !important;
            background: #0a1323 !important; color: #e7efff !important;
            border: 1px solid #30435f !important; border-radius: 11px !important;
        }
        .stTextArea textarea:focus, .stTextInput input:focus {
            border-color: #8b7cff !important; box-shadow: 0 0 0 1px #8b7cff !important;
        }
        [data-testid="stFileUploader"] section {
            background: #111d31; border: 1px dashed #405575; border-radius: 12px;
        }
        [data-testid="stSelectbox"] > div > div {
            background: #111d31; border-color: #30435f; border-radius: 10px;
        }
        .stButton > button, .stDownloadButton > button {
            min-height: 2.65rem; border-radius: 10px !important;
            font-weight: 750 !important; letter-spacing: .015em;
            border: 1px solid #354967;
            transition: border-color .15s ease, transform .15s ease, filter .15s ease;
        }
        .stButton > button:hover, .stDownloadButton > button:hover {
            border-color: #8b7cff !important; transform: translateY(-1px); filter: brightness(1.08);
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(100deg, #7567f5, #4e7ee8) !important;
            border: 1px solid #8f84ff !important; color: white !important;
            box-shadow: 0 8px 22px rgba(105,95,235,.22);
        }
        [data-testid="stMetric"] {
            background: #111d31; border: 1px solid #2a3d59;
            border-radius: 12px; padding: .85rem .95rem;
        }
        [data-testid="stMetricLabel"] { color: #a9bad1 !important; font-size: .78rem !important; }
        [data-testid="stMetricValue"] {
            color: #f1f5ff !important; font-family: "Cascadia Code", monospace;
            font-size: 1.7rem !important;
        }
        [data-testid="stTabs"] [role="tablist"] { gap: .25rem; border-bottom: 1px solid #2b3b55; }
        [data-testid="stTabs"] button[role="tab"] { padding: .65rem .8rem; color: #aebdd2; font-weight: 650; }
        [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
            color: #bcb4ff; border-bottom-color: #8b7cff;
        }
        [data-testid="stAlert"] { border-radius: 11px; }
        .uparse-foot {
            color: #8294af; font-size: .78rem; margin-top: 1.5rem;
            padding: 1rem 0 .3rem; text-align: center; border-top: 1px solid #1e2c43;
        }
        @media (max-width: 900px) {
            .block-container { padding: 1rem 1rem 2rem; }
            .uparse-header { padding: 1.2rem; border-radius: 16px; }
            .uparse-title { font-size: 1.8rem; }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# Example loader
VALID_DIR = ROOT / "tests" / "valid_programs"
INVALID_DIR = ROOT / "tests" / "invalid_programs"


def example_map() -> dict[str, tuple[Path, str]]:
    items: dict[str, tuple[Path, str]] = {}
    for folder, group in ((VALID_DIR, "valid"), (INVALID_DIR, "invalid")):
        if not folder.exists():
            continue
        for path in sorted(folder.glob("*.upr")):
            items[f"[{group}] {path.name}"] = (path, path.stem.split("_")[-1])
    return items


EXAMPLES = example_map()
DEFAULT_SOURCE = """START demo {
    INTEGER a = 5;
    INTEGER b = 2;
    SHOW(a + b * 3);
    SHOW(a / b);

    WHEN (a > b) {
        SHOW("greater");
    } OTHERWISE {
        SHOW("smaller");
    }
}
"""

if "source" not in st.session_state:
    st.session_state.source = DEFAULT_SOURCE
if "read_values" not in st.session_state:
    st.session_state.read_values = ""
if "result" not in st.session_state:
    st.session_state.result = None
if "last_source" not in st.session_state:
    st.session_state.last_source = ""


def load_example():
    key = st.session_state.get("example_picker")
    if not key or key.startswith("—"):
        return
    path, _ = EXAMPLES[key]
    st.session_state.source = path.read_text(encoding="utf-8")
    st.session_state.read_values = "10" if path.stem == "vm_valid_04" else ""
    st.session_state.result = None


# Header
st.markdown(
    """
    <div class="uparse-header">
        <h1 class="uparse-title">UparSe <span>Compiler Project</span>
            <span class="uparse-badge">Made by: Alyan . Sanial . Shahmeer</span>
        </h1>
        <div class="uparse-sub">
            Source > Tokens > AST > Semantic Analysis > TAC > Optimizer > Target ISA > Simulated VM
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

left, right = st.columns([1.02, 1.08], gap="large")

# Left: editor + controls
with left:
    with st.container(border=True):
        st.subheader("01 — Source program")

        st.selectbox(
            "Load an example",
            ["— choose a sample —", *EXAMPLES.keys()],
            key="example_picker",
            on_change=load_example,
        )

        uploaded = st.file_uploader(
            "Or open your own .upr file",
            type=["upr", "txt"],
            help="Your file is read into the editor below. The compiler never sees the upload widget itself.",
        )
        if uploaded is not None:
            upload_token = f"{uploaded.name}:{uploaded.size}"
            if st.session_state.get("upload_token") != upload_token:
                st.session_state.source = uploaded.read().decode("utf-8")
                st.session_state.read_values = ""
                st.session_state.result = None
                st.session_state.upload_token = upload_token

        source = st.text_area(
            "UparSe source (.upr)",
            key="source",
            height=430,
            help="Type or paste your own UparSe code here. Keywords are uppercase.",
        )

        st.download_button(
            "Save source (.upr)",
            data=source,
            file_name="my_program.upr",
            mime="text/plain",
            use_container_width=True,
        )

        c1, c2 = st.columns([1.4, 1])
        with c1:
            read_values = st.text_input(
                "READ inputs",
                key="read_values",
                placeholder="e.g. 10 20",
                help="Space-separated values consumed by READ statements.",
            )
        with c2:
            use_optimizer = st.checkbox("Run optimizer", value=True)

        run = st.button("Compile & Run", type="primary", use_container_width=True)
        if st.button("Clear output", use_container_width=True):
            st.session_state.result = None

    with st.container(border=True):
        st.markdown("<h3>Keyboard / language help</h3>", unsafe_allow_html=True)
        st.markdown(
            """
            <div class="uparse-sub">
                Keywords: START FUNCTION INTEGER DECIMAL CHARACTER TEXT BOOLEAN
                WHEN OTHERWISE SWITCH CASE DEFAULT FOR WHILE DO BREAK CONTINUE
                SHOW INPUT AND OR NOT TRUE FALSE GIVEBACK VOID.<br><br>
                Operators: + - * / % &nbsp; &gt; &lt; &gt;= &lt;= == != &nbsp;
                = += -= *= /= %= &nbsp; AND OR NOT.<br><br>
                Comments: <code>// line</code> or <code>/* block */</code>.
            </div>
            """,
            unsafe_allow_html=True,
        )

# Compile action
if run:
    if not source.strip():
        st.error("Source program is empty.")
    else:
        try:
            st.session_state.result = compile_source(
                source,
                inputs=read_values.split(),
                use_optimizer=use_optimizer,
            )
            st.session_state.last_source = source
        except Exception as exc:  # noqa: BLE001
            st.session_state.result = {
                "error": f"{type(exc).__name__}: {exc}",
                "tokens": "",
                "ast": "",
                "tac": "",
                "target": "",
                "registers": {},
                "cost": 0,
                "output": [],
            }

result = st.session_state.result

# Right: results
with right:
    phases = ["LEX", "PARSE", "SEMANTIC", "TAC", "OPT", "CODEGEN", "VM"]
    active = result is not None and "error" not in result
    if active and not use_optimizer:
        phase_class = {p: ("phase done" if p != "OPT" else "phase off") for p in phases}
    else:
        phase_class = {p: ("phase done" if active else "phase") for p in phases}

    with st.container(border=True):
        st.markdown("<h3>Pipeline status</h3>", unsafe_allow_html=True)
        st.markdown(
            '<div class="pipeline">'
            + "".join(
                f'<span class="{phase_class[p]}">{p}</span>'
                for p in phases
            )
            + "</div>",
            unsafe_allow_html=True,
        )

        if result is None:
            st.markdown(
                '<div class="status-wait">Waiting for compilation. Select Compile & Run to start.</div>',
                unsafe_allow_html=True,
            )
        elif "error" in result:
            st.markdown(
                f'<div class="status-ok" style="color:var(--err);border-color:rgba(251,113,133,.5);'
                f'background:rgba(251,113,133,.12);">Compilation failed</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="status-ok">Compilation successful - '
                f'{len(result["output"])} output line(s)</div>',
                unsafe_allow_html=True,
            )

        if result and "error" not in result:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Target cost", result["cost"])
            m2.metric("Registers", len(result["registers"]))
            m3.metric("TAC lines", len(result["tac"].splitlines()))
            m4.metric("Target lines", len(result["target"].splitlines()))

    if result and "error" in result:
        st.error(result["error"])

    with st.container(border=True):
        st.subheader("02 — Compiler reports")

        if not result:
            st.info("Reports will appear here after compilation.")
        elif "error" not in result:
            tabs = st.tabs(["Program Output", "Tokens", "AST", "Symbols", "TAC", "Optimization", "Target", "Registers"])

            with tabs[0]:
                if result["output"]:
                    for i, line in enumerate(result["output"], 1):
                        st.code(f"{i:>2} | {line}", language="text")
                else:
                    st.caption("Program produced no output.")

            reports = [
                (tabs[1], "Tokens", result["tokens"], "tokens"),
                (tabs[2], "AST", result["ast"], "ast"),
                (tabs[3], "Symbol table", result.get("symbols", ""), "text"),
                (tabs[4], "Optimized TAC", result["tac"], "tac"),
                (tabs[6], "Target instructions", result["target"], "asm"),
            ]
            for tab, title, report_text, key in reports:
                with tab:
                    st.markdown(f"**{title}**")
                    st.code(report_text or "(empty)", language=key)
                    st.download_button(
                        f"Download {key}.txt",
                        data=report_text,
                        file_name=f"uparse_{key}.txt",
                        mime="text/plain",
                        key=f"download_{key}",
                    )

            with tabs[5]:
                st.markdown("**Before optimization — Phase 5**")
                st.code(result.get("original_tac", "") or "(empty)", language="tac")
                st.markdown("**After optimization — Phase 6**")
                st.code(result["tac"] or "(empty)", language="tac")

            with tabs[7]:
                st.json(result["registers"])

st.markdown(
    '<div class="uparse-foot">UparSe Compiler Studio v1.1 - optional UI - '
    'compiler core uses Python standard library only</div>',
    unsafe_allow_html=True,
)
