"""Portable, escaped FinOps comparison reports."""
import csv
import io
import html

def report_rows(result):
    rows = []
    for key, value in result.items():
        if isinstance(value, dict):
            rows.extend((key+"."+k,str(v)) for k,v in value.items())
        else:
            rows.append((key,str(value)))
    return rows

def safe_cell(value):
    value = str(value)
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t","\r","\n")):
        return "'"+value
    return value

def comparison_csv(result):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["field","value"])
    writer.writerows((safe_cell(k),safe_cell(v)) for k,v in report_rows(result))
    return stream.getvalue()

def comparison_html(result):
    rows = "".join("<tr><th>"+html.escape(k)+"</th><td>"+html.escape(v)+"</td></tr>" for k,v in report_rows(result))
    return '<!doctype html><html lang="en"><meta charset="utf-8"><title>FinOps comparison</title><h1>FinOps comparison</h1><p>Observed differences are not causal savings. Contains account information.</p><table>'+rows+'</table></html>'
