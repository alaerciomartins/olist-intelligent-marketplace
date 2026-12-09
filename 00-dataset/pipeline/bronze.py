"""Camada BRONZE: leitura dos CSVs crus, sem nenhuma transformacao de negocio.

A unica coisa que acontece aqui e tipagem: datas viram datetime e CEPs viram
string. Nada e removido, corrigido ou deduplicado — a bronze precisa continuar
sendo um espelho fiel do arquivo original para que o relatorio de qualidade
possa medir o estrago.
"""
import pandas as pd

from config import ARQUIVOS, BRONZE, DATAS, DTYPES


def carregar(nome: str) -> pd.DataFrame:
    """Le uma tabela crua pelo nome logico (ex: 'orders')."""
    caminho = BRONZE / ARQUIVOS[nome]
    # utf-8-sig: o arquivo de traducao de categorias vem com BOM
    df = pd.read_csv(
        caminho,
        dtype=DTYPES.get(nome),
        parse_dates=DATAS.get(nome),
        encoding="utf-8-sig",
    )
    df.attrs["tabela"] = nome
    df.attrs["linhas_origem"] = len(df)
    return df


def carregar_todas() -> dict[str, pd.DataFrame]:
    """Le as 9 tabelas e devolve um dicionario nome -> DataFrame."""
    return {nome: carregar(nome) for nome in ARQUIVOS}


if __name__ == "__main__":
    for nome, df in carregar_todas().items():
        print(f"{nome:14s} {len(df):>9,} linhas  {len(df.columns):>2} colunas")
