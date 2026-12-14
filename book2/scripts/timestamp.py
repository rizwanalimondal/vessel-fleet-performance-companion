report_utc = "2023-01-02 12:00"

year = int(report_utc[:4])       # characters 0 to 3: "2023"
month = int(report_utc[5:7])     # characters 5 and 6: "01"
date = report_utc[:10]           # "2023-01-02"
quarter = f"{year}Q{(month - 1) // 3 + 1}"
print(date, quarter)
