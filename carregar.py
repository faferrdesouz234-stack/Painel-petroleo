"""Leitura dos dados por poço da ANP e consultas sobre eles."""
import glob
import zipfile

import pandas as pd

from excecoes import (ArquivoNaoEncontradoError, ColunaAusenteError,
                      DadosInvalidosError, FiltroInvalidoError)

PROD = "Petróleo (bbl/dia)"
GAS = "Gás Natural (Mm³/dia)"
COLUNAS_OBRIGATORIAS = [PROD, "Período", "Bacia", "Nome Poço"]


class CarregadorANP:
    """Lê os ZIPs da ANP de uma pasta e devolve uma tabela única."""

    def __init__(self, pasta="."):
        self.pasta = pasta

    @staticmethod
    def _converter_numero(serie):
        """Converte número no padrão brasileiro (1.234,56) para float."""
        texto = serie.astype(str).str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
        return pd.to_numeric(texto, errors="coerce")

    @staticmethod
    def _ler_csv(zip_aberto, nome, ambiente):
        """Lê um CSV de dentro do ZIP e marca se é de Mar ou de Terra."""
        try:
            with zip_aberto.open(nome) as arquivo:
                tabela = pd.read_csv(arquivo, sep=";", encoding="utf-8-sig",
                                     skiprows=[1, 2], low_memory=False)
        except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as erro:
            raise DadosInvalidosError(f"Não consegui ler o arquivo '{nome}': {erro}") from erro
        tabela.columns = tabela.columns.str.strip()
        tabela["Ambiente"] = ambiente
        return tabela

    def _ler_zip(self, caminho):
        """Devolve as tabelas (Mar e Terra) de um ZIP. O Pré-sal já está dentro de Mar."""
        partes = []
        try:
            with zipfile.ZipFile(caminho) as zip_aberto:
                for nome in zip_aberto.namelist():
                    base = nome.split("/")[-1]
                    if base.endswith("_Mar.csv"):
                        partes.append(self._ler_csv(zip_aberto, nome, "Mar"))
                    elif base.endswith("_Terra.csv"):
                        partes.append(self._ler_csv(zip_aberto, nome, "Terra"))
        except zipfile.BadZipFile as erro:
            raise DadosInvalidosError(f"O arquivo '{caminho}' não é um ZIP válido.") from erro
        return partes

    def carregar(self):
        """Junta todos os ZIPs da pasta em um DataFrame já limpo."""
        caminhos = sorted(glob.glob(f"{self.pasta}/*.zip"))
        if not caminhos:
            raise ArquivoNaoEncontradoError(
                "Nenhum ZIP encontrado na mesma pasta do app. Coloque os arquivos da ANP lá.")

        partes = []
        for caminho in caminhos:
            partes.extend(self._ler_zip(caminho))
        if not partes:
            raise DadosInvalidosError("Os ZIPs não têm nenhum arquivo terminado em _Mar.csv ou _Terra.csv.")

        tabela = pd.concat(partes, ignore_index=True)
        faltando = [c for c in COLUNAS_OBRIGATORIAS if c not in tabela.columns]
        if faltando:
            raise ColunaAusenteError("ZIPs da ANP", faltando)

        tabela[PROD] = self._converter_numero(tabela[PROD])
        if GAS in tabela.columns:
            tabela[GAS] = self._converter_numero(tabela[GAS])
        tabela = tabela.dropna(subset=[PROD])
        if tabela.empty:
            raise DadosInvalidosError("Nenhuma linha com produção de petróleo válida nos arquivos.")
        tabela["Período"] = tabela["Período"].astype(str)
        return tabela


class ProducaoPorPoco:
    """Dados de produção por poço, com filtros e cálculos usados no painel."""

    def __init__(self, tabela):
        self.tabela = tabela

    @property
    def periodos(self):
        return sorted(self.tabela["Período"].unique())

    @property
    def bacias(self):
        return sorted(self.tabela["Bacia"].dropna().unique())

    @property
    def vazia(self):
        return self.tabela.empty

    @property
    def numero_de_pocos(self):
        return self.tabela["Nome Poço"].nunique()

    def filtrar(self, inicio, fim, ambientes, bacias=None):
        """Devolve uma nova ProducaoPorPoco só com o que passou nos filtros."""
        if inicio > fim:
            raise FiltroInvalidoError("O período inicial não pode ser depois do período final.")
        t = self.tabela
        t = t[(t["Período"] >= inicio) & (t["Período"] <= fim) & (t["Ambiente"].isin(ambientes))]
        if bacias:
            t = t[t["Bacia"].isin(bacias)]
        return ProducaoPorPoco(t)

    def media_por_bacia(self):
        """Produção média mensal de cada bacia, da maior para a menor."""
        por_mes = self.tabela.groupby(["Período", "Bacia"])[PROD].sum()
        return por_mes.groupby("Bacia").mean().sort_values(ascending=False)

    def total_mensal(self):
        return self.tabela.groupby("Período")[PROD].sum()

    def evolucao_por_bacia(self, bacias):
        recorte = self.tabela[self.tabela["Bacia"].isin(bacias)]
        return recorte.groupby(["Período", "Bacia"])[PROD].sum().unstack()

    def tabela_por_bacia(self):
        resumo = self.tabela.groupby("Bacia")[PROD].agg(
            Total="sum", Media="mean", Pico="max", Registros="count")
        return resumo.sort_values("Total", ascending=False).round(1)
