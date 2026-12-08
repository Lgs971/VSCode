import pandas as pd

df = pd.read_csv(
    "PS_LibreAcces_Personne_activite.csv",
    sep=";",
    dtype=str,
    low_memory=False
)

# Vérifier les noms des colonnes
print(df.columns.tolist())

kines_gp = df[
    (df["Libelle profession"].str.contains("KINES", case=False, na=False))
    &
    (df["Code département"] == "971")
]

colonnes = [
    "Numéro RPPS",
    "Nom d'exercice",
    "Prénom d'exercice",
    "Libelle profession",
    "Adresse",
    "Code postal",
    "Commune"
]

kines_gp[colonnes].to_excel(
    "Kines_Guadeloupe_RPPS.xlsx",
    index=False
)