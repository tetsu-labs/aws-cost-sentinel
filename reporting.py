import csv
import io
from sentinel import number

def yen(value,rate):
    return str(number(rate)*value)

def csv_report(rows):
    out=io.StringIO()
    fields=["service","meter","current_usd","proposed_usd","savings_usd"]
    writer=csv.DictWriter(out,fieldnames=fields)
    writer.writeheader()
    for row in rows:
        clean=dict(row)
        for key in ("service","meter"):
            value=str(clean[key])
            if value.lstrip().startswith(("=","+","-","@")) or value.startswith(("\t","\r","\n")):
                value="'"+value
            clean[key]=value
        writer.writerow(clean)
    return out.getvalue()
