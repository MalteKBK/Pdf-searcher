import re
import streamlit as st
import fitz  # PyMuPDF


def extract_text_by_page(pdf_bytes: bytes):
    """Returnerer liste af (side_index, tekst)."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages = []
    for i in range(doc.page_count):
        text = doc.load_page(i).get_text("text")
        pages.append((i, text or ""))
    doc.close()
    return pages


def find_after(text: str, needle: str, n_chars: int, until_newline: bool, case_sensitive: bool):
    """
    Finder første forekomst af needle i text og returnerer substringen efter needle.
    Returnerer None hvis ikke fundet.
    """
    if not needle:
        return None

    flags = 0 if case_sensitive else re.IGNORECASE
    pattern = re.escape(needle)

    m = re.search(pattern, text, flags=flags)
    if not m:
        return None

    start = m.end()
    after = text[start:]

    if until_newline:
        # tag tekst indtil første linjeskift (eller hele hvis intet linjeskift)
        cut = after.splitlines()[0] if after else ""
        return cut.strip()

    # ellers tag N tegn
    return after[:n_chars].strip()


st.set_page_config(page_title="PDF: find tekst efter nøgleord", layout="wide")
st.title("PDF-søgning: vis teksten efter et ord/sætning")

uploaded = st.file_uploader("Upload PDF", type=["pdf"])

col1, col2, col3 = st.columns([2, 1, 1])
with col1:
    needle = st.text_input("Søg efter (ord/sætning)", value="")
with col2:
    case_sensitive = st.checkbox("Case-sensitive", value=False)
with col3:
    until_newline = st.checkbox("Stop ved linjeskift", value=True)

n_chars = st.slider("Hvis ikke 'Stop ved linjeskift': antal tegn at vise efter match", 10, 500, 120)

search_all = st.checkbox("Find ALLE matches (kan være langsommere)", value=False)

if uploaded:
    pdf_bytes = uploaded.read()
    pages = extract_text_by_page(pdf_bytes)

    if st.button("Søg"):
        if not needle.strip():
            st.warning("Indtast et ord/sætning at søge efter.")
            st.stop()

        results = []

        if search_all:
            # Find alle matches, side for side
            flags = 0 if case_sensitive else re.IGNORECASE
            pattern = re.compile(re.escape(needle), flags=flags)

            for page_idx, page_text in pages:
                for m in pattern.finditer(page_text):
                    start = m.end()
                    after = page_text[start:]

                    if until_newline:
                        snippet = (after.splitlines()[0] if after else "").strip()
                    else:
                        snippet = after[:n_chars].strip()

                    # lidt kontekst omkring match (valgfrit)
                    context_start = max(0, m.start() - 40)
                    context_end = min(len(page_text), m.end() + 40)
                    context = page_text[context_start:context_end].replace("\n", " ")

                    results.append(
                        {
                            "side": page_idx + 1,
                            "match": needle,
                            "efter": snippet,
                            "kontekst": context,
                        }
                    )
        else:
            # Find første match (hurtigst)
            for page_idx, page_text in pages:
                snippet = find_after(
                    text=page_text,
                    needle=needle,
                    n_chars=n_chars,
                    until_newline=until_newline,
                    case_sensitive=case_sensitive,
                )
                if snippet is not None:
                    results.append(
                        {"side": page_idx + 1, "match": needle, "efter": snippet}
                    )
                    break

        if not results:
            st.error("Ingen match fundet i PDF’en.")
        else:
            st.success(f"Fandt {len(results)} match.")
            st.json(results, expanded=True)

            # pænere visning
            st.subheader("Resultater")
            for r in results:
                st.markdown(f"**Side {r['side']}**")
                st.code(r["efter"] if r["efter"] else "(tomt)", language="text")
                if "kontekst" in r:
                    st.caption(f"Kontekst: {r['kontekst']}")
                st.divider()
else:
    st.info("Upload en PDF for at komme i gang.")