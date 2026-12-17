"""Exceções próprias do projeto de produção de petróleo."""


class ErroDadosPetroleo(Exception):
    """Erro base: todos os erros de dados do projeto herdam dela."""


class ArquivoNaoEncontradoError(ErroDadosPetroleo):
    """Um arquivo ou ZIP necessário não está na pasta do app."""


class DadosInvalidosError(ErroDadosPetroleo):
    """O arquivo existe, mas o conteúdo está vazio, corrompido ou fora do formato."""


class ColunaAusenteError(ErroDadosPetroleo):
    """Falta uma coluna que o painel precisa para funcionar."""

    def __init__(self, arquivo, colunas):
        self.arquivo = arquivo
        self.colunas = list(colunas)
        super().__init__(f"No arquivo '{arquivo}' faltam as colunas: {', '.join(self.colunas)}.")


class FiltroInvalidoError(ErroDadosPetroleo):
    """Os filtros escolhidos não fazem sentido (ex.: período inicial depois do final)."""
