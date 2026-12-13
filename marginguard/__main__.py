import argparse,json
from pathlib import Path
from .audit import read_rows,reconcile,persist,export_excel,HEADERS

def main():
    p=argparse.ArgumentParser(description="MarginGuard three-way purchase audit")
    for k in HEADERS: p.add_argument("--"+k,required=True)
    p.add_argument("--db",default="runtime/audits.sqlite")
    p.add_argument("--output",default="output/audit.xlsx")
    a=p.parse_args()
    try:
        report=reconcile({k:read_rows(getattr(a,k),k) for k in HEADERS})
        persist(report,a.db); export_excel(report,a.output)
        print(json.dumps(report,indent=2,ensure_ascii=False))
    except (ValueError,OSError) as e:
        p.exit(2,f"Audit rejected: {e}\n")
if __name__=="__main__": main()
