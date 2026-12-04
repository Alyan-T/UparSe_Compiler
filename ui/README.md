# Optional Streamlit interface

Browser UI for the UparSe compiler. It contains **no compiler logic** — it only
calls `main.compile_source()` and displays the returned tokens, AST, TAC,
target program, register map, cost and output.

## Run

From the `CompilerProject` folder:

```powershell
pip install -r ui/requirements.txt
streamlit run ui/app.py
```

Browser opens at `http://localhost:8501`.

Optional smoke test (uses Streamlit's own `AppTest`, no browser needed):

```powershell
python ui/smoke_test.py
```

Tested with Streamlit 1.67.0: 6/6 checks PASS.

## Features

- Fully editable source editor — type or paste your own `.upr` code directly.
- "Open your own .upr file" uploader and "Save source (.upr)" download button.
- Sample programs (valid + invalid) are optional shortcuts; selecting one replaces the editor content.
- `READ` input box and optimizer on/off toggle.
- **Compile & Run** button; results appear on the right side.
- Tabs: Output / Tokens / AST / TAC / Target / Registers.
- Pipeline status chips, cost + register metrics, download buttons.
- Clean error display for lexer/parser/semantic/codegen/VM failures.

## Academic note

Streamlit is an **optional demo dependency**. The compiler core (`lexer/`,
`parser/`, `semantic/`, `intermediate/`, `optimizer/`, `target/`, `main.py`)
still uses Python standard library only. Mention this acknowledgement in viva.
