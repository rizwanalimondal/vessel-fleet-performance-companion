import pandas as pd
from sqlalchemy import create_engine, text

engine = create_engine("sqlite:///data/example.sqlite")

ships = pd.read_csv("data/raw/fleet/vessel_particulars_fleet.csv")
ships.to_sql("ships", engine, if_exists="replace", index=False)

query = text("""
    SELECT vessel, ship_type, dwt
    FROM ships
    WHERE dwt > :minimum
    ORDER BY dwt DESC
""")
with engine.connect() as connection:
    large = pd.read_sql(query, connection, params={"minimum": 60000})
print(large)
engine.dispose()
