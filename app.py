
import streamlit as st
import pandas as pd
import numpy as np
from io import BytesIO

st.set_page_config(page_title="Agente EX-Tarifário", page_icon="🧮", layout="wide")

st.title("🧮 Agente EX-Tarifário (NCM ➜ EX & II)")

st.markdown("""
**Como funciona:**

1) Faça upload da sua **base de EX-Tarifário** (CSV/Excel) com as colunas: `NCM`, `Ex`, `II_Default`, `II_Ex`.
2) Opcionalmente, faça upload da sua planilha **Produtos (.xlsx)** para preencher as colunas **EX TARIFÁRIO** e **I.I** automaticamente e baixar a versão atualizada.

> Dica: Se o NCM tiver pontos/traços (ex.: 9018.12.10), o agente normaliza automaticamente.
""")

with st.sidebar:
    st.header("📥 Base EX-Tarifário")
    ex_file = st.file_uploader("Envie o arquivo da base EX (CSV ou Excel)", type=["csv","xlsx","xls"])
    ex_tab  = st.text_input("Nome da aba (se Excel)", value="ExTarifario")
    st.caption("Mínimo necessário na base EX: `NCM`, `Ex`, e ao menos **uma** alíquota (`II_Default` e/ou `II_Ex`).")

def load_ex_df(uploaded, tab):
    if uploaded is None:
        return None, "Carregue um arquivo da base EX (CSV/Excel) na barra lateral."
    try:
        name = uploaded.name.lower()
        if name.endswith(".csv"):
            df = pd.read_csv(uploaded, sep=None, engine="python")
        else:
            df = pd.read_excel(uploaded, sheet_name=tab)
        # Normalize columns
        df.columns = [str(c).strip() for c in df.columns]
        # map required cols (case-insensitive)
        def find_col(cands):
            cols_up = [c.upper() for c in df.columns]
            for cand in cands:
                if cand.upper() in cols_up:
                    return df.columns[cols_up.index(cand.upper())]
            return None
        col_ncm = find_col(["NCM"])
        col_ex  = find_col(["EX","EX TARIFARIO","EX-TARIFARIO"])
        col_iid = find_col(["II_DEFAULT","II DEFAULT","ALIQ II DEFAULT"])
        col_iie = find_col(["II_EX","II EX","ALIQ II EX"])

        if not col_ncm or not col_ex:
            return None, "Base EX precisa ter ao menos as colunas NCM e Ex."
        if not col_iid and not col_iie:
            return None, "Base EX precisa ter II_Default e/ou II_Ex."

        # Clean
        def norm_ncm(x):
            if pd.isna(x): return np.nan
            return "".join(ch for ch in str(x) if ch.isdigit() or ch==".")
        df["__NCM__"] = df[col_ncm].map(norm_ncm)
        df["__EX__"]  = df[col_ex].astype(str).str.strip()
        df["__II_DEFAULT__"] = df[col_iid] if col_iid else 0
        df["__II_EX__"]      = df[col_iie] if col_iie else 0
        df = df.dropna(subset=["__NCM__"])
        # dedupe
        df = df.drop_duplicates(subset=["__NCM__","__EX__"], keep="first")
        return df[["__NCM__","__EX__","__II_DEFAULT__","__II_EX__"]].rename(
            columns={"__NCM__":"NCM","__EX__":"Ex","__II_DEFAULT__":"II_Default","__II_EX__":"II_Ex"}
        ), None
    except Exception as e:
        return None, f"Erro ao ler base EX: {e}"

ex_df, ex_err = load_ex_df(ex_file, ex_tab)
if ex_err:
    st.info(ex_err)
else:
    st.success(f"Base EX carregada com {len(ex_df):,} linhas.")
    with st.expander("Pré-visualização da base EX", expanded=False):
        st.dataframe(ex_df.head(50), use_container_width=True)

def lookup_ex(ncm):
    if ex_df is None: 
        return {"ex":"", "ii":0.0}
    key = "".join(ch for ch in str(ncm) if ch.isdigit() or ch==".")
    if not key:
        return {"ex":"", "ii":0.0}
    # take first match for NCM
    sub = ex_df[ex_df["NCM"]==key]
    if sub.empty:
        return {"ex":"", "ii":0.0}
    row = sub.iloc[0]
    ex = row["Ex"] if pd.notna(row["Ex"]) else ""
    ii = row["II_Ex"] if (ex and pd.notna(row["II_Ex"])) else (row["II_Default"] if pd.notna(row["II_Default"]) else 0.0)
    try:
        ii = float(ii)
    except:
        ii = 0.0
    return {"ex": ex, "ii": ii}

tab1, tab2 = st.tabs(["🔎 Consulta por NCM", "📦 Processar planilha Produtos"])

with tab1:
    st.subheader("Consulta rápida")
    ncm_input = st.text_input("Digite um NCM", placeholder="ex.: 9018.12.10")
    if st.button("Consultar", disabled=(ex_df is None)):
        res = lookup_ex(ncm_input)
        col1, col2 = st.columns(2)
        col1.metric("EX-Tarifário", res["ex"] or "—")
        col2.metric("Alíquota II aplicada", f"{res['ii']:.4f}")
    st.caption("Se o NCM não existir na base enviada, retorna vazio/0.")

with tab2:
    st.subheader("Atualizar sua planilha Produtos")
    st.write("A planilha precisa ter os cabeçalhos **NCM**, **EX TARIFÁRIO** e **I.I** (linha 1).")
    prod_file = st.file_uploader("Envie sua planilha Produtos (.xlsx)", type=["xlsx"])
    prod_tab  = st.text_input("Nome da aba de Produtos", value="Produtos")

    def update_prod(df):
        up = [c.upper().strip() for c in df.columns]
        def find(name):
            return df.columns[up.index(name.upper())] if name.upper() in up else None
        c_ncm = find("NCM")
        c_ex  = find("EX TARIFÁRIO") or find("EX TARIFARIO")
        c_ii  = find("I.I")
        if not c_ncm or not c_ex or not c_ii:
            raise ValueError("Planilha Produtos precisa ter cabeçalhos: NCM, EX TARIFÁRIO e I.I")
        out = df.copy()
        # apply lookup row-wise
        def apply_row(ncm):
            r = lookup_ex(ncm)
            return pd.Series([r["ex"], r["ii"]])
        out[[c_ex, c_ii]] = out[c_ncm].apply(apply_row)
        return out

    if st.button("Processar", disabled=(ex_df is None or prod_file is None)):
        try:
            prod_df = pd.read_excel(prod_file, sheet_name=prod_tab)
            updated = update_prod(prod_df)
            st.success("Planilha processada com sucesso!")
            st.dataframe(updated.head(50), use_container_width=True)

            # download
            bio = BytesIO()
            with pd.ExcelWriter(bio, engine="xlsxwriter") as writer:
                updated.to_excel(writer, sheet_name=prod_tab, index=False)
            st.download_button(
                "⬇️ Baixar planilha atualizada (.xlsx)",
                data=bio.getvalue(),
                file_name="Produtos_atualizados.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        except Exception as e:
            st.error(f"Erro ao processar: {e}")
