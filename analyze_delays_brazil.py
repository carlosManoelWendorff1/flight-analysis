# analyze_delays_brazil.py
# Requer: pandas, numpy, matplotlib, requests (opcional)
import os
import glob
import pandas as pd
import numpy as np
from datetime import datetime

DATA_DIR = "./data"   # ajuste para a pasta onde estão os CSVs mensais
OUT_DIR = "./out"
os.makedirs(OUT_DIR, exist_ok=True)

def read_monthly_csv(path):
    # tenta ler com separador ';' e encoding latin1 (formato do exemplo)
    return pd.read_csv(path, sep=';', quotechar='"', encoding="latin1", skiprows=1, low_memory=False)

def normalize_cols(df):
    df = df.copy()
    df.columns = [str(c).strip().upper().replace(" ", "_") for c in df.columns]
    # remover acentos simples (opcional)
    import unicodedata
    def remove_acc(s):
        if not isinstance(s, str): return s
        return ''.join(ch for ch in unicodedata.normalize('NFD', s) if unicodedata.category(ch) != 'Mn')
    df.columns = [remove_acc(c) for c in df.columns]
    return df

def parse_datetime_cols(df):
    # heurística: colunas que contenham PREVISTA/REAL/PARTIDA/CHEGADA -> parse dd/mm/YYYY HH:MM
    for c in df.columns:
        lc = c.lower()
        if any(k in lc for k in ("prevista","prev","part","saida","decol","chegada","real","hora")):
            try:
                dt = pd.to_datetime(df[c], format="%d/%m/%Y %H:%M", errors="coerce", dayfirst=True)
                if dt.notna().sum() > 0:
                    df[c + "_DT"] = dt
            except Exception:
                pass
    return df

def build_features(df):
    # usa PARTIDA_PREVISTA_DT como referência
    if "PARTIDA_PREVISTA_DT" in df.columns and df["PARTIDA_PREVISTA_DT"].notna().sum() > 0:
        df["YEAR"] = df["PARTIDA_PREVISTA_DT"].dt.year
        df["MONTH"] = df["PARTIDA_PREVISTA_DT"].dt.month
        df["WEEKDAY"] = df["PARTIDA_PREVISTA_DT"].dt.day_name()
        df["DEP_HOUR_FLOAT"] = (
            df["PARTIDA_PREVISTA_DT"].dt.hour + df["PARTIDA_PREVISTA_DT"].dt.minute / 60.0
        )
    elif "CHEGADA_PREVISTA_DT" in df.columns and df["CHEGADA_PREVISTA_DT"].notna().sum() > 0:
        df["YEAR"] = df["CHEGADA_PREVISTA_DT"].dt.year
        df["MONTH"] = df["CHEGADA_PREVISTA_DT"].dt.month
        df["WEEKDAY"] = df["CHEGADA_PREVISTA_DT"].dt.day_name()
        df["DEP_HOUR_FLOAT"] = (
            df["CHEGADA_PREVISTA_DT"].dt.hour + df["CHEGADA_PREVISTA_DT"].dt.minute / 60.0
        )
    else:
        df["YEAR"] = np.nan

    # atraso: diferença entre partidas reais e previstas
    if "PARTIDA_REAL_DT" in df.columns and "PARTIDA_PREVISTA_DT" in df.columns:
        df["DELAY_MINUTES"] = (df["PARTIDA_REAL_DT"] - df["PARTIDA_PREVISTA_DT"]).dt.total_seconds() / 60.0
    elif "CHEGADA_REAL_DT" in df.columns and "CHEGADA_PREVISTA_DT" in df.columns:
        df["DELAY_MINUTES"] = (df["CHEGADA_REAL_DT"] - df["CHEGADA_PREVISTA_DT"]).dt.total_seconds() / 60.0
    else:
        df["DELAY_MINUTES"] = np.nan

    # atraso se > 15 minutos
    df["IS_DELAYED"] = df["DELAY_MINUTES"].apply(
        lambda x: True if pd.notna(x) and x > 15 else False
    )

    # fallback pelo STATUS
    if df["DELAY_MINUTES"].notna().sum() == 0 and "SITUAA§A£O_VOO" in df.columns:
        df["IS_DELAYED"] = df["SITUAA§A£O_VOO"].astype(str).str.upper().apply(
            lambda s: True if ("CANCEL" in s or "ATRAS" in s) else False
        )

    # período do dia
    def period(h):
        if pd.isna(h):
            return "UNKNOWN"
        if 0 <= h < 6:
            return "Night(0-5)"
        if 6 <= h < 12:
            return "Morning(6-11)"
        if 12 <= h < 18:
            return "Afternoon(12-17)"
        if 18 <= h < 24:
            return "Evening(18-23)"
        return "UNKNOWN"

    if "DEP_HOUR_FLOAT" in df.columns:
        df["PERIOD_OF_DAY"] = df["DEP_HOUR_FLOAT"].map(period)

    return df


def detect_code_columns(df):
    # heurística por conteúdo: colunas que contenham muitos valores 3-4 letras uppercase -> aeroporto/icao
    airport_cols = []
    airline_cols = []
    for c in df.columns:
        sample = df[c].dropna().astype(str).head(300)
        if sample.apply(lambda s: len(s) in (3,4) and s.isupper()).sum() > 20:
            airport_cols.append(c)
        if sample.apply(lambda s: 2 <= len(s) <= 6 and s.isupper()).sum() > 20:
            airline_cols.append(c)
    return airport_cols, airline_cols

# ========== pipeline ==============
all_files = glob.glob(os.path.join(DATA_DIR, "*.csv"))
print(f"Arquivos encontrados: {len(all_files)}")
dfs = []
for f in all_files:
    dfm = read_monthly_csv(f)
    dfm = normalize_cols(dfm)
    dfm = parse_datetime_cols(dfm)
    dfs.append(dfm)
df = pd.concat(dfs, ignore_index=True, sort=False)
print("Colunas disponíveis:", df.columns.tolist())
print(df.head())
df = build_features(df)
df = df[df["YEAR"].between(2001, 2003)]

airport_cols, airline_cols = detect_code_columns(df)
if airport_cols:
    df["ORIGIN_AIRPORT"] = df[airport_cols[0]].astype(str)
    if len(airport_cols) > 1:
        df["DEST_AIRPORT"] = df[airport_cols[1]].astype(str)
if airline_cols:
    df["AIRLINE"] = df[airline_cols[0]].astype(str)

# agregações solicitadas
per_origin = df.groupby("ORIGIN_AIRPORT").agg(total_flights=("IS_DELAYED","count"), delayed=("IS_DELAYED","sum")).reset_index().sort_values("delayed", ascending=False)
delays_per_year = df.groupby("YEAR").agg(total_delayed=("IS_DELAYED","sum"), total_flights=("IS_DELAYED","count")).reset_index().sort_values("YEAR")
wday_by_year = df[df["IS_DELAYED"]].groupby(["YEAR","WEEKDAY"]).size().reset_index(name="delays")
period_by_year = df[df["IS_DELAYED"]].groupby(["YEAR","PERIOD_OF_DAY"]).size().reset_index(name="delays")
airline_year = df[df["IS_DELAYED"]].groupby(["YEAR","AIRLINE"]).size().reset_index(name="delays")

# Lê o arquivo de códigos
airline_codes = pd.read_csv("./airport-codes.csv")

# Normaliza colunas (caso seja igual ao dataset global do datahub)
airline_codes.columns = [c.strip().upper() for c in airline_codes.columns]

# ===== depois de calcular airline_year =====
# Obs: airport-codes.csv tem aeroportos, não companhias aéreas.
# Então aqui podemos enriquecer os aeroportos (não as companhias).
if "IDENT" in airline_codes.columns:
    code_col = "IDENT"
elif "ICAO_CODE" in airline_codes.columns:
    code_col = "ICAO_CODE"
else:
    code_col = airline_codes.columns[0]  # fallback

# Exemplo: enriquecer ORIGIN_AIRPORT
per_origin_named = per_origin.merge(
    airline_codes[[code_col, "NAME"]], left_on="ORIGIN_AIRPORT", right_on=code_col, how="left"
)
per_origin_named["AIRPORT_NAME"] = per_origin_named["NAME"].fillna(per_origin_named["ORIGIN_AIRPORT"])

# Salvar
per_origin_named.to_csv(os.path.join(OUT_DIR, "delays_summary_by_airport_named.csv"), index=False)
# salvar
per_origin.to_csv(os.path.join(OUT_DIR, "delays_summary_by_airport.csv"), index=False)
delays_per_year.to_csv(os.path.join(OUT_DIR, "delays_per_year.csv"), index=False)
wday_by_year.to_csv(os.path.join(OUT_DIR, "delays_wday_by_year.csv"), index=False)
period_by_year.to_csv(os.path.join(OUT_DIR, "delays_period_by_year.csv"), index=False)
airline_year.to_csv(os.path.join(OUT_DIR, "delays_by_year_airline.csv"), index=False)
df.to_csv(os.path.join(OUT_DIR, "processed_all.csv"), index=False)

print("Saída gravada em:", OUT_DIR)
