"""Série nacional e produção por bacia do Boletim Mensal da ANP."""
import pandas as pd

from excecoes import ArquivoNaoEncontradoError, ColunaAusenteError, DadosInvalidosError


class BoletimNacional:
    """Guarda a série mensal do Brasil e o ranking de bacias de set/2026."""

    COLUNAS_SERIE = ["mes", "petroleo_mil_bbl_dia", "presal_mil_boe_dia", "total_mil_boe_dia"]
    COLUNAS_BACIAS = ["bacia", "petroleo_bbl_dia"]

    def __init__(self, arquivo_serie="serie_nacional.csv", arquivo_bacias="bacias_set2026.csv"):
        self.serie = self._ler(arquivo_serie, self.COLUNAS_SERIE)
        self.bacias = self._ler(arquivo_bacias, self.COLUNAS_BACIAS).set_index("bacia")

    @staticmethod
    def _ler(caminho, colunas):
        """Lê um CSV conferindo se existe, se tem dados e se tem as colunas esperadas."""
        try:
            tabela = pd.read_csv(caminho)
        except FileNotFoundError as erro:
            raise ArquivoNaoEncontradoError(f"Não encontrei o arquivo '{caminho}'.") from erro
        except (pd.errors.EmptyDataError, pd.errors.ParserError) as erro:
            raise DadosInvalidosError(f"O arquivo '{caminho}' está vazio ou mal formatado.") from erro
        faltando = [c for c in colunas if c not in tabela.columns]
        if faltando:
            raise ColunaAusenteError(caminho, faltando)
        if tabela.empty:
            raise DadosInvalidosError(f"O arquivo '{caminho}' não tem nenhuma linha de dados.")
        return tabela

    def producao_mensal(self):
        """Série pronta para o gráfico de linha (índice = mês)."""
        return self.serie.set_index("mes")[["petroleo_mil_bbl_dia"]]

    def producao_em(self, mes):
        """Produção nacional (mil bbl/dia) em um mês, como inteiro."""
        linhas = self.serie.loc[self.serie["mes"] == mes, "petroleo_mil_bbl_dia"]
        if linhas.empty:
            raise DadosInvalidosError(f"O mês {mes} não está na série nacional.")
        return int(linhas.iloc[0])

    def ultima_producao(self):
        return int(self.serie["petroleo_mil_bbl_dia"].iloc[-1])

    def variacao_desde(self, mes):
        """Variação percentual da última produção em relação a um mês (0,05 = +5%)."""
        base = self.producao_em(mes)
        if base == 0:
            raise DadosInvalidosError(f"A produção de {mes} é zero, não dá para calcular a variação.")
        return self.ultima_producao() / base - 1

    def participacao_presal(self):
        total = self.serie["total_mil_boe_dia"].iloc[-1]
        if total == 0:
            raise DadosInvalidosError("O total nacional (boe/dia) é zero, não dá para calcular o pré-sal.")
        return self.serie["presal_mil_boe_dia"].iloc[-1] / total

    def maiores_bacias(self, quantidade=8):
        return self.bacias["petroleo_bbl_dia"].head(quantidade)

    def participacao_das_maiores(self, quantidade=2):
        total = self.bacias["petroleo_bbl_dia"].sum()
        if total == 0:
            raise DadosInvalidosError("A soma das bacias é zero, não dá para calcular a participação.")
        return self.maiores_bacias(quantidade).sum() / total
