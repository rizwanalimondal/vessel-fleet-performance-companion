import pandas as pd

sheet = pd.read_excel("data/raw/fulmar_fuel_2024.xlsx", sheet_name="2024", header=2)
print(sheet.shape)
print(sheet.dtypes)
print(sheet[["Date", "Consumed (t)", "Tank change (t)", "Gap (t)"]].tail(2))
