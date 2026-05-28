"""
SAP Parser — handles flat-file CSV exports from SAP MM (Materials Management).
Format chosen: ME2M/MB51 transaction export (tab/semicolon delimited).

Real SAP exports from ME2M (purchase orders by material) contain:
- Werks (Plant), Buchungsdatum (Posting Date), Material, Menge (Quantity),
  Mengeneinheit (Unit of Measure), Nettopreis (Net Price), Waehrung (Currency)
- German column headers in EU-configured systems
- Units: KG, G, L, M3, TO (tonne), ST (piece/each), KWH
- Dates: DD.MM.YYYY format
- Plant codes like 1000, 2000 that map to physical locations

We normalize to: mass→kg, volume→L, energy→kWh.
"""
import pandas as pd
import io
from decimal import Decimal

# Maps SAP UoM codes → (canonical_unit, multiplier_to_canonical)
UNIT_MAP = {
    'KG': ('kg', Decimal('1')),
    'G': ('kg', Decimal('0.001')),
    'TO': ('kg', Decimal('1000')),       # tonne
    'T': ('kg', Decimal('1000')),
    'LB': ('kg', Decimal('0.453592')),
    'L': ('L', Decimal('1')),
    'LTR': ('L', Decimal('1')),
    'M3': ('L', Decimal('1000')),
    'GAL': ('L', Decimal('3.78541')),
    'KWH': ('kWh', Decimal('1')),
    'MWH': ('kWh', Decimal('1000')),
    'GJ': ('kWh', Decimal('277.778')),
    'ST': ('unit', Decimal('1')),        # Stück = piece, can't normalize further
}

# Maps SAP material descriptions → ESG category + scope
MATERIAL_CATEGORY_MAP = {
    'diesel': ('diesel', 1),
    'dieselkraftstoff': ('diesel', 1),
    'benzin': ('petrol', 1),
    'petrol': ('petrol', 1),
    'erdgas': ('natural_gas', 1),
    'natural gas': ('natural_gas', 1),
    'heizoel': ('heating_oil', 1),
    'heating oil': ('heating_oil', 1),
    'strom': ('grid_electricity', 2),
    'electricity': ('grid_electricity', 2),
    'flugreise': ('flight', 3),
}

# German → English column aliases
COLUMN_ALIASES = {
    'Werks': 'plant',
    'Buchungsdatum': 'posting_date',
    'Material': 'material_code',
    'Materialkurztext': 'material_description',
    'Menge': 'quantity',
    'Mengeneinheit': 'unit',
    'Nettopreis': 'net_price',
    'Waehrung': 'currency',
    'Belegdatum': 'document_date',
    'Lieferant': 'vendor',
    # English variants (some SAP configs output English)
    'Plant': 'plant',
    'Posting Date': 'posting_date',
    'Material Description': 'material_description',
    'Quantity': 'quantity',
    'Unit': 'unit',
    'Net Price': 'net_price',
    'Currency': 'currency',
}


def parse(file_bytes: bytes, filename: str) -> list[dict]:
    """
    Returns list of dicts with keys:
      raw_data, parse_error, category, scope, activity_value,
      activity_unit, activity_date, facility_code
    """
    # Detect delimiter: SAP exports use ; in EU locales, \t in others
    sample = file_bytes[:2048].decode('utf-8', errors='replace')
    delimiter = ';' if sample.count(';') > sample.count('\t') else '\t'

    try:
        df = pd.read_csv(
            io.BytesIO(file_bytes),
            sep=delimiter,
            encoding='utf-8-sig',   # handles BOM from SAP
            dtype=str,
            thousands='.',          # SAP EU format: 1.234,56
            decimal=',',
        )
    except Exception as e:
        return [{'raw_data': {}, 'parse_error': f'File read failed: {e}'}]

    # Normalize column names
    df.rename(columns={k: v for k, v in COLUMN_ALIASES.items() if k in df.columns}, inplace=True)
    df.columns = [c.strip() for c in df.columns]

    results = []
    for idx, row in df.iterrows():
        raw = {k: (None if str(v) == 'nan' else v) for k, v in row.to_dict().items()}
        result = {'raw_data': raw, 'parse_error': '', 'row_index': idx}

        try:
            # Parse date — SAP uses DD.MM.YYYY
            date_str = str(raw.get('posting_date') or raw.get('document_date') or '').strip()
            activity_date = _parse_date(date_str)

            qty_str = str(raw.get('quantity', '')).strip().replace(',', '.')
            quantity = Decimal(qty_str)

            unit_raw = str(raw.get('unit', '')).strip().upper()
            if unit_raw not in UNIT_MAP:
                raise ValueError(f"Unknown unit: {unit_raw}")
            canonical_unit, multiplier = UNIT_MAP[unit_raw]
            normalized_qty = quantity * multiplier

            mat_desc = str(raw.get('material_description', '')).strip().lower()
            category, scope = _classify_material(mat_desc)

            result.update({
                'category': category,
                'scope': scope,
                'activity_value': normalized_qty,
                'activity_unit': canonical_unit,
                'activity_date': activity_date,
                'facility_code': str(raw.get('plant', '')).strip(),
            })
        except Exception as e:
            result['parse_error'] = str(e)

        results.append(result)

    return results


def _parse_date(date_str: str):
    from datetime import datetime
    for fmt in ('%d.%m.%Y', '%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y'):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Cannot parse date: {date_str!r}")


def _classify_material(description: str):
    for keyword, (category, scope) in MATERIAL_CATEGORY_MAP.items():
        if keyword in description:
            return category, scope
    return 'unclassified_procurement', 3  # default: Scope 3 supply chain
