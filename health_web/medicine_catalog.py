"""Read the supplied CSV as an untrusted candidate index, never clinical evidence.

Free-text usage/warnings/notes and the file's own verification flag cannot promote
a row to verified product information. Only the reviewed official-document store
can provide ingredient, form, indication, adverse-effect and interaction facts.
"""
from functools import lru_cache
from pathlib import Path
import csv
import hashlib
import json
try:
    from .turkish_nlp import fold
except ImportError:
    from turkish_nlp import fold

HERE=Path(__file__).resolve().parent
CSV_PATH=HERE/'data'/'medicines.csv'
REQUIRED={'brand_name','product_variant','active_ingredient','usage','side_effects',
          'warnings','source_url','general_safety_source','verified_date','verification_status','notes'}


@lru_cache(maxsize=1)
def candidates():
    with CSV_PATH.open(encoding='utf-8-sig',newline='') as stream:
        reader=csv.DictReader(stream)
        if not REQUIRED<=set(reader.fieldnames or []):
            raise ValueError('Medicine CSV is missing required columns')
        rows=list(reader)
    if any(any(row.get(key) is None for key in REQUIRED) or None in row or
           not row['brand_name'].strip() for row in rows):
        raise ValueError('Medicine CSV contains a malformed or empty brand row')
    return rows


def brands():
    return list(dict.fromkeys(row['brand_name'].strip() for row in candidates()))


def find_brand(brand):
    """Find actual CSV rows without treating their contents as instructions."""
    return [row for row in candidates() if fold(row['brand_name'].strip())==fold(brand.strip())]


@lru_cache(maxsize=1)
def reviewed_products():
    return json.loads((HERE/'drug_knowledge.json').read_text(encoding='utf-8'))['products']


def reviewed_match(row):
    """A CSV flag alone is insufficient; match the exact reviewed product fields."""
    for product in reviewed_products():
        expected=dict(product_variant=product['name'],
            active_ingredient=', '.join(name+' '+strength for _,name,strength in product['ingredients']),
            usage=product['purpose'],side_effects=product['effects'],warnings=product['warnings'],
            verified_date=product['checked_on'])
        if (fold(row['brand_name'])==fold(product['brand'])
            and product['verification']=='official_documents_reviewed'
            and row['verification_status']=='URUN_KT_KUB_DOGRULANDI'
            and all(row.get(key)==value for key,value in expected.items())
            and row['source_url'] in [ref['url'] for ref in product['sources']]):
            return product['id']
    return None


def record_status(brand):
    rows=find_brand(brand)
    if not rows:return None
    fields=['product_variant','active_ingredient','usage','side_effects','warnings','source_url','verified_date']
    return dict(brand=rows[0]['brand_name'].strip(),
                verification_statuses=list(dict.fromkeys(row['verification_status'] for row in rows)),
                missing_fields=[field for field in fields if not any(row[field].strip() for row in rows)],
                product_verified=all(reviewed_match(row) is not None for row in rows))


def audit():
    reviewed=reviewed_products()
    records=[]
    for row_number,row in enumerate(candidates(),start=2):
        matches=[p['id'] for p in reviewed if fold(p['brand'])==fold(row['brand_name'].strip())]
        records.append(dict(csv_row=row_number,brand=row['brand_name'],
                            csv_verification_status=row['verification_status'],
                            reviewed_product_ids=matches,
                            verified_csv_product_id=reviewed_match(row),
                            decision='ask_for_exact_product' if matches else 'no_reviewed_product',
                            clinical_fields_imported=False))
    return dict(source_file='data/medicines.csv',source_sha256=hashlib.sha256(CSV_PATH.read_bytes()).hexdigest(),
                checked_on='2026-10-26',row_count=len(records),
                brands_with_reviewed_products=sum(bool(r['reviewed_product_ids']) for r in records),
                brands_without_reviewed_products=sum(not r['reviewed_product_ids'] for r in records),
                records=records)


if __name__=='__main__':
    report=audit()
    (HERE/'medicine_catalog_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('CSV brands:',report['row_count'])
    print('With reviewed products:',report['brands_with_reviewed_products'])
    print('Without reviewed products:',report['brands_without_reviewed_products'])
