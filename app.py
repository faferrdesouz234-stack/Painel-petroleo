import streamlit as st

from boletim import BoletimNacional
from carregar import CarregadorANP, ProducaoPorPoco
from excecoes import ErroDadosPetroleo


@st.cache_data
def carregar_tabela():
    return CarregadorANP(".").carregar()


def milhar(valor, casas=0):
    """Formata com ponto de milhar, como no Brasil (1234567 -> 1.234.567)."""
    return f"{valor:,.{casas}f}".replace(",", ".")


class PainelPetroleo:
    """Monta a tela do painel: filtros laterais e as cinco abas."""

    def __init__(self, producao, boletim, erro_boletim=None):
        self.producao = producao
        self.boletim = boletim
        self.erro_boletim = erro_boletim

    def exibir(self):
        st.title("🛢️ Produção de petróleo no Brasil: Ormuz e bacias")
        st.caption("Fonte: ANP (Produção por Poço e Boletim Mensal). "
                   "Autor: Felipe Augusto Ferreira de Souza, UFRJ.")

        try:
            filtrada = self._aplicar_filtros()
        except ErroDadosPetroleo as erro:
            st.error(str(erro))
            return

        abas = st.tabs(["Contexto", "Produção e Ormuz", "Ranking", "Evolução", "Dados"])
        with abas[0]:
            self._aba_contexto()
        with abas[1]:
            self._aba_ormuz()

        if filtrada.vazia:
            for aba in abas[2:]:
                with aba:
                    st.warning("Nenhum dado por poço com esses filtros.")
            return

        with abas[2]:
            self._aba_ranking(filtrada)
        with abas[3]:
            self._aba_evolucao(filtrada)
        with abas[4]:
            self._aba_dados(filtrada)

    def _aplicar_filtros(self):
        """Desenha os filtros da lateral e devolve os dados já filtrados."""
        periodos = self.producao.periodos
        st.sidebar.header("Filtros (dados por poço)")
        if len(periodos) > 1:
            inicio, fim = st.sidebar.select_slider(
                "Período", options=periodos, value=(periodos[0], periodos[-1]))
        else:
            inicio = fim = periodos[0]
        ambientes = st.sidebar.multiselect("Ambiente", ["Mar", "Terra"], default=["Mar", "Terra"])
        bacias = st.sidebar.multiselect("Bacias (vazio = todas)", self.producao.bacias)
        return self.producao.filtrar(inicio, fim, ambientes, bacias)

    def _aba_contexto(self):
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

    def _aba_ormuz(self):
        st.subheader("Produção nacional de petróleo, set/2025 a set/2026")
        if self.boletim is None:
            st.error(self.erro_boletim)
            return
        try:
            self._mostrar_serie_nacional()
        except ErroDadosPetroleo as erro:
            st.error(str(erro))

    def _mostrar_serie_nacional(self):
        b = self.boletim
        st.line_chart(b.producao_mensal())
        janeiro = b.producao_em("2026-01")
        ultima = b.ultima_producao()
        col1, col2, col3 = st.columns(3)
        col1.metric("Jan/2026 (mil bbl/dia)", milhar(janeiro))
        col2.metric("Set/2026 (mil bbl/dia)", milhar(ultima), f"{b.variacao_desde('2026-01'):+.1%}")
        col3.metric("Pré-sal em set/2026", f"{b.participacao_presal():.1%}")
        st.markdown(
            "A produção **não caiu** depois do início da crise (mar/2026): subiu de forma quase contínua. "
            "Isso mostra que os fatos aconteceram **ao mesmo tempo**, não que Ormuz causou ou deixou de causar "
            "algo. Outros fatores, como novas plataformas no pré-sal, também pesam."
        )
        st.subheader("Produção por bacia em set/2026")
        st.bar_chart(b.maiores_bacias(8))
        st.caption(f"Santos e Campos juntas: {b.participacao_das_maiores(2):.0%} do petróleo. "
                   "Fonte: Boletim da Produção de Petróleo e Gás Natural, ANP, set/2026. "
                   "Esta aba não usa os filtros da lateral.")

    def _aba_ranking(self, dados):
        st.subheader("Ranking de bacias (dados por poço)")
        media = dados.media_por_bacia()
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Produção média (mil bbl/dia)", milhar(dados.total_mensal().mean() / 1000))
        c2.metric("Poços no filtro", milhar(dados.numero_de_pocos))
        c3.metric("Bacia líder", media.index[0])
        c4.metric("Participação da líder", f"{media.iloc[0] / media.sum():.0%}")
        quantas = min(10, len(media))
        if len(media) > 3:
            quantas = st.slider("Quantas bacias mostrar", 3, min(15, len(media)), quantas)
        st.bar_chart(media.head(quantas))
        st.caption("Produção média mensal (bbl/dia somando todos os poços da bacia).")

    def _aba_evolucao(self, dados):
        st.subheader("Evolução ao longo do tempo (dados por poço)")
        if len(self.producao.periodos) < 3:
            st.info("Poucos meses carregados. Adicione mais ZIPs da ANP na mesma pasta do app para ver a evolução.")
        escolhidas = st.multiselect("Bacias no gráfico", sorted(dados.tabela["Bacia"].unique()),
                                    default=dados.media_por_bacia().head(5).index.tolist())
        if escolhidas:
            st.line_chart(dados.evolucao_por_bacia(escolhidas))

    def _aba_dados(self, dados):
        st.subheader("Tabela por bacia")
        tabela = dados.tabela_por_bacia()
        st.dataframe(tabela, use_container_width=True)
        st.download_button("Baixar tabela (CSV)", tabela.to_csv().encode("utf-8"), "bacias.csv", "text/csv")


def main():
    st.set_page_config(page_title="Petróleo no Brasil (ANP)", page_icon="🛢️", layout="wide")

    try:
        producao = ProducaoPorPoco(carregar_tabela())
    except ErroDadosPetroleo as erro:
        st.error(str(erro))
        st.stop()

    # Se o Boletim falhar, só a aba "Produção e Ormuz" mostra o erro; as outras seguem funcionando.
    try:
        boletim, erro_boletim = BoletimNacional(), None
    except ErroDadosPetroleo as erro:
        boletim, erro_boletim = None, str(erro)

    PainelPetroleo(producao, boletim, erro_boletim).exibir()


main()
