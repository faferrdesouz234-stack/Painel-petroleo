import glob, zipfile
import pandas as pd

PROD = "Petróleo (bbl/dia)"
GAS = "Gás Natural (Mm³/dia)"


def _num(serie):
    """Converte número brasileiro (1.234,56) para float."""
    s = serie.astype(str).str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(s, errors="coerce")


def carregar_dados(pasta="dados"):
    """Lê todos os ZIPs da pasta. Usa só Mar e Terra (Presal já está dentro de Mar)."""
    partes = []
    for caminho in sorted(glob.glob(f"{pasta}/*.zip")):
        with zipfile.ZipFile(caminho) as z:
            for nome in z.namelist():
                base = nome.split("/")[-1]
                if base.endswith("_Mar.csv") or base.endswith("_Terra.csv"):
                    with z.open(nome) as f:
                        d = pd.read_csv(f, sep=";", encoding="utf-8-sig",
                                        skiprows=[1, 2], low_memory=False)
                    d.columns = d.columns.str.strip()
                    d["Ambiente"] = "Mar" if base.endswith("_Mar.csv") else "Terra"
                    partes.append(d)
    if not partes:
        return pd.DataFrame()
    df = pd.concat(partes, ignore_index=True)
    df[PROD] = _num(df[PROD])
    if GAS in df.columns:
        df[GAS] = _num(df[GAS])
    df = df.dropna(subset=[PROD])
    df["Período"] = df["Período"].astype(str)
    return df
