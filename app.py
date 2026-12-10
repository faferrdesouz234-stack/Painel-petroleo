import streamlit as st
import pandas as pd
from carregar import carregar_dados, PROD

st.set_page_config(page_title="Petróleo no Brasil (ANP)", page_icon="🛢️", layout="wide")


@st.cache_data
def dados():
    return carregar_dados(".")


df = dados()
if df.empty:
    st.error("Nenhum ZIP encontrado na mesma pasta do app. Coloque os arquivos da ANP lá.")
    st.stop()

st.title("🛢️ Produção de petróleo no Brasil: Ormuz e bacias")
st.caption("Fonte: ANP (Produção por Poço e Boletim Mensal). Autor: Felipe Augusto Ferreira de Souza, UFRJ.")

# ---------- filtros (valem para as abas de dados por poço) ----------
periodos = sorted(df["Período"].unique())
st.sidebar.header("Filtros (dados por poço)")
if len(periodos) > 1:
    ini, fim = st.sidebar.select_slider("Período", options=periodos, value=(periodos[0], periodos[-1]))
else:
    ini = fim = periodos[0]
ambientes = st.sidebar.multiselect("Ambiente", ["Mar", "Terra"], default=["Mar", "Terra"])
bacias = st.sidebar.multiselect("Bacias (vazio = todas)", sorted(df["Bacia"].dropna().unique()))

f = df[(df["Período"] >= ini) & (df["Período"] <= fim) & (df["Ambiente"].isin(ambientes))]
if bacias:
    f = f[f["Bacia"].isin(bacias)]

aba1, abaO, aba2, aba3, aba4 = st.tabs(["Contexto", "Produção e Ormuz", "Ranking", "Evolução", "Dados"])

with aba1:
    st.subheader("Por que olhar para isso?")
    st.markdown(
        "A crise do Estreito de Ormuz, que começou em março de 2026, mexeu com o mercado mundial de "
        "petróleo: por ali passa cerca de 20% do petróleo do mundo. O Brasil não depende de Ormuz para "
        "exportar, mas sente o efeito nos preços. A pergunta do trabalho é: **a produção brasileira foi "
        "afetada? E onde ela está concentrada?**\n\n"
        "O estado do Rio de Janeiro responde por cerca de 86% do petróleo nacional (Boletim ANP, set/2026), "
        "então o tema pesa na economia de quem mora aqui (royalties e participações).\n\n"
        "**Como o painel responde:** a aba *Produção e Ormuz* usa a série mensal do Boletim da ANP; "
        "as abas *Ranking*, *Evolução* e *Dados* usam os dados por poço da ANP."
    )
    st.info("Escreva aqui o que **você** achou de surpreendente nos dados (edite este texto no app.py).")

with abaO:
    st.subheader("Produção nacional de petróleo, set/2025 a set/2026")
    serie = pd.read_csv("serie_nacional.csv")
    st.line_chart(serie.set_index("mes")[["petroleo_mil_bbl_dia"]])
    jan = int(serie.loc[serie.mes == "2026-01", "petroleo_mil_bbl_dia"].iloc[0])
    ult = int(serie["petroleo_mil_bbl_dia"].iloc[-1])
    a, b, c = st.columns(3)
    a.metric("Jan/2026 (mil bbl/dia)", f"{jan:,}".replace(",", "."))
    b.metric("Set/2026 (mil bbl/dia)", f"{ult:,}".replace(",", "."), f"{ult/jan-1:+.1%}")
    c.metric("Pré-sal em set/2026", f"{serie['presal_mil_boe_dia'].iloc[-1]/serie['total_mil_boe_dia'].iloc[-1]:.1%}")
    st.markdown(
        "A produção **não caiu** depois do início da crise (mar/2026): subiu de forma quase contínua. "
        "Isso mostra que os fatos aconteceram **ao mesmo tempo**, não que Ormuz causou ou deixou de causar "
        "algo. Outros fatores, como novas plataformas no pré-sal, também pesam."
    )
    st.subheader("Produção por bacia em set/2026")
    bac = pd.read_csv("bacias_set2026.csv").set_index("bacia")
    st.bar_chart(bac["petroleo_bbl_dia"].head(8))
    p2 = bac["petroleo_bbl_dia"].head(2).sum() / bac["petroleo_bbl_dia"].sum()
    st.caption(f"Santos e Campos juntas: {p2:.0%} do petróleo. Fonte: Boletim da Produção de Petróleo e Gás Natural, ANP, set/2026. Esta aba não usa os filtros da lateral.")

if f.empty:
    for ab in (aba2, aba3, aba4):
        with ab:
            st.warning("Nenhum dado por poço com esses filtros.")
    st.stop()

soma = f.groupby(["Período", "Bacia"])[PROD].sum().groupby("Bacia").mean().sort_values(ascending=False)
mensal = f.groupby("Período")[PROD].sum()

with aba2:
    st.subheader("Ranking de bacias (dados por poço)")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Produção média (mil bbl/dia)", f"{mensal.mean()/1000:,.0f}".replace(",", "."))
    c2.metric("Poços no filtro", f"{f['Nome Poço'].nunique():,}".replace(",", "."))
    c3.metric("Bacia líder", soma.index[0])
    c4.metric("Participação da líder", f"{soma.iloc[0]/soma.sum():.0%}")
    n = min(10, len(soma))
    if len(soma) > 3:
        n = st.slider("Quantas bacias mostrar", 3, min(15, len(soma)), n)
    st.bar_chart(soma.head(n))
    st.caption("Produção média mensal (bbl/dia somando todos os poços da bacia).")

with aba3:
    st.subheader("Evolução ao longo do tempo (dados por poço)")
    if len(periodos) < 3:
        st.info("Poucos meses carregados. Adicione mais ZIPs da ANP na mesma pasta do app para ver a evolução.")
    sel = st.multiselect("Bacias no gráfico", sorted(f["Bacia"].unique()), default=soma.head(5).index.tolist())
    if sel:
        st.line_chart(f[f["Bacia"].isin(sel)].groupby(["Período", "Bacia"])[PROD].sum().unstack())

with aba4:
    st.subheader("Tabela por bacia")
    tab = (f.groupby("Bacia")[PROD].agg(Total="sum", Media="mean", Pico="max", Registros="count")
             .sort_values("Total", ascending=False).round(1))
    st.dataframe(tab, use_container_width=True)
    st.download_button("Baixar tabela (CSV)", tab.to_csv().encode("utf-8"), "bacias.csv", "text/csv")
