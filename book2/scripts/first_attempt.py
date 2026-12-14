import pandas as pd

folder = "data/raw/raw_exports/"
for name in ["cormorant_vessel_portal.csv", "fulmar_agent_report.csv", "petrel_fleet_office.csv"]:
    try:
        table = pd.read_csv(folder + name)
        print(name, table.shape)
    except Exception as error:
        print(name, type(error).__name__, error)

office = pd.read_csv(folder + "petrel_fleet_office.csv", sep=";")
print(office.dtypes.value_counts())
print(office[["DATE_LOCALE", "TE_AV", "CONSO_PP_KG", "VIT_EAU"]].head(2))
