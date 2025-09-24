# analysis_delays_brazil.ipynb
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

OUT_DIR = "./out"

# Carregar os CSVs já agregados
df_airport = pd.read_csv(f"{OUT_DIR}/delays_summary_by_airport.csv")
df_year = pd.read_csv(f"{OUT_DIR}/delays_per_year.csv")
df_wday = pd.read_csv(f"{OUT_DIR}/delays_wday_by_year.csv")
df_period = pd.read_csv(f"{OUT_DIR}/delays_period_by_year.csv")
df_airline = pd.read_csv(f"{OUT_DIR}/delays_by_year_airline.csv")

# Se tiver versão com nomes de aeroportos, usar ela
try:
    df_airport_named = pd.read_csv(f"{OUT_DIR}/delays_summary_by_airport_named.csv")
    df_airport = df_airport_named
    airport_name_col = "AIRPORT_NAME"
except Exception:
    airport_name_col = "ORIGIN_AIRPORT"

sns.set(style="whitegrid")

# 1) Aeroporto com mais atrasos no geral
top_airports = df_airport.sort_values("delayed", ascending=False).head(10)
plt.figure(figsize=(10,5))
sns.barplot(data=top_airports, x=airport_name_col, y="delayed", palette="Reds_r")
plt.title("Top 10 aeroportos com mais atrasos")
plt.ylabel("Voos atrasados")
plt.xlabel("Aeroporto")
plt.xticks(rotation=45, ha="right")
plt.show()

# 2) Evolução de atrasos ao longo dos anos
plt.figure(figsize=(10,5))
sns.lineplot(data=df_year, x="YEAR", y="total_delayed", marker="o", label="Voos atrasados")
sns.lineplot(data=df_year, x="YEAR", y="total_flights", marker="s", label="Total de voos", color="gray")
plt.title("Evolução de atrasos e voos ao longo do período")
plt.ylabel("Quantidade")
plt.legend()
plt.show()

# Taxa de atrasos
df_year["delay_rate"] = df_year["total_delayed"] / df_year["total_flights"]
plt.figure(figsize=(10,5))
sns.lineplot(data=df_year, x="YEAR", y="delay_rate", marker="o", color="red")
plt.title("Taxa de atrasos (%) ao longo do período")
plt.ylabel("Taxa de atrasos (%)")
plt.gca().yaxis.set_major_formatter(plt.matplotlib.ticker.PercentFormatter(1))
plt.show()

# 3) Dias da semana com mais atrasos (por ano)
plt.figure(figsize=(12,6))
order_days = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
sns.barplot(data=df_wday, x="WEEKDAY", y="delays", hue="YEAR", order=order_days)
plt.title("Dias da semana com mais atrasos (por ano)")
plt.ylabel("Atrasos")
plt.xlabel("Dia da semana")
plt.show()

# 4) Período do dia com mais atrasos (por ano)
plt.figure(figsize=(12,6))
order_periods = ["Night(0-5)", "Morning(6-11)", "Afternoon(12-17)", "Evening(18-23)"]
sns.barplot(data=df_period, x="PERIOD_OF_DAY", y="delays", hue="YEAR", order=order_periods)
plt.title("Período do dia com mais atrasos (por ano)")
plt.ylabel("Atrasos")
plt.xlabel("Período do dia")
plt.show()

# 5) Companhia que mais atrasa (por ano)
plt.figure(figsize=(12,6))
sns.barplot(data=df_airline.sort_values("delays", ascending=False),
            x="AIRLINE", y="delays", hue="YEAR")
plt.title("Companhias aéreas com mais atrasos (por ano)")
plt.ylabel("Atrasos")
plt.xlabel("Companhia (ICAO)")
plt.xticks(rotation=45, ha="right")
plt.show()
