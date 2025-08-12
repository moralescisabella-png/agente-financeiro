
# Agente EX-Tarifário (NCM ➜ EX & II)

App para consultar EX-Tarifário e alíquota de II por NCM e atualizar sua planilha **Produtos** automaticamente.

## Como usar no Streamlit Cloud (grátis)
1. Crie um repositório no GitHub e envie estes 2 arquivos:
   - `app.py`
   - `requirements.txt`
2. Acesse https://share.streamlit.io → **New app** → selecione seu repositório e defina:
   - Branch: `main` (ou a que você usar)
   - File path: `app.py`
3. Clique em **Deploy**. O Streamlit vai gerar uma URL pública.

## Como usar
1. Faça upload da sua **base EX** (CSV/Excel) com colunas: `NCM`, `Ex`, `II_Default`, `II_Ex`.
2. Faça upload da sua planilha **Produtos (.xlsx)** e informe o nome da aba (ex.: `Produtos`).
3. Clique em **Processar** e baixe a versão atualizada.

> Se seus NCMs tiverem pontos/traços, não tem problema — o app normaliza.
