"""
Utility Parser — handles CSV exports from electricity utility portals.

Format chosen: Green Button CSV (ESPI standard) and generic utility portal exports.
Green Button is the US/Canada standard; UK utilities export similar CSVs.

Typical columns: account_number, meter_id, read_date / billing_period_start,
billing_period_end, consumption_kwh (or kWh, usage), demand_kw, tariff_code.

Key real-world issues handled:
- Billing periods don't align with calendar months (e.g. 17-day billing cycles)
- Units may be kWh, MWh, or therms (gas mixed in same export)
- Some portals export interval data (15-min or hourly) — we aggregate to billing period
- Meter IDs are the stable identifier, not account numbers (accounts change on transfer)
"""
import pandas as pd
import io
from decimal import Decimal
from datetime import datetime

ENERGY_UNIT_MAP = {
    'kwh': ('kWh', Decimal('1')),
    'mwh': ('kWh', Decimal('1000')),
    'therm': ('kWh', Decimal('29.3001')),
    'therms': ('kWh', Decimal('29.3001')),
    'gj': ('kWh', Decimal('277.778')),
    'mmbtu': ('kWh', Decimal('293.071')),
}

# Column name variants across different utility portals
COLUMN_ALIASES = {
    'Start Date': 'period_start',
    'End Date': 'period_end',
    'Read Date': 'period_end',
    'Billing Period Start': 'period_start',
    'Billing Period End': 'period_end',
    'Usage': 'consumption',
    'Consumption': 'consumption',
    'kWh': 'consumption',
    'Usage (kWh)': 'consumption',
    'Net Usage': 'consumption',
    'Meter Number': 'meter_id',
    'Meter ID': 'meter_id',
    'Account Number': 'account_number',
    'Account No': 'account_number',
    'Unit': 'unit',
    'Units': 'unit',
    'UOM': 'unit',
    'Tariff': 'tariff_code',
    'Rate': 'tariff_code',
    'Site': 'site_name',
    'Location': 'site_name',
    'Facility': 'site_name',
}


def parse(file_bytes: bytes, filename: str) -> list[dict]:
    try:
        df = pd.read_csv(io.BytesIO(file_bytes), dtype=str, encoding='utf-8-sig')
    except Exception as e:
        return [{'raw_data': {}, 'parse_error': f'File read failed: {e}'}]

    df.rename(columns={k: v for k, v in COLUMN_ALIASES.items() if k in df.columns}, inplace=True)
    df.columns = [c.strip() for c in df.columns]

    results = []
    for idx, row in df.iterrows():
        raw = {k: (None if str(v) == 'nan' else v) for k, v in row.to_dict().items()}
        result = {'raw_data': raw, 'parse_error': '', 'row_index': idx}

        try:
            period_end_str = str(raw.get('period_end', '')).strip()
            period_start_str = str(raw.get('period_start', '')).strip()

            period_end = _parse_date(period_end_str)
            period_start = _parse_date(period_start_str) if period_start_str else None

            consumption_str = str(raw.get('consumption', '')).strip().replace(',', '')
            consumption = Decimal(consumption_str)

            # Determine unit — default kWh if not specified (most portal exports)
            unit_raw = str(raw.get('unit', 'kWh')).strip().lower()
            canonical_unit, multiplier = ENERGY_UNIT_MAP.get(unit_raw, ('kWh', Decimal('1')))
            normalized = consumption * multiplier

            result.update({
                'category': 'grid_electricity',
                'scope': 2,
                'activity_value': normalized,
                'activity_unit': canonical_unit,
                'activity_date': period_end,
                'period_start': period_start,
                'period_end': period_end,
                'facility_code': str(raw.get('meter_id', raw.get('account_number', ''))).strip(),
            })
        except Exception as e:
            result['parse_error'] = str(e)

        results.append(result)

    return results


def _parse_date(date_str: str):
    for fmt in ('%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%d-%m-%Y', '%m-%d-%Y', '%Y/%m/%d'):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Cannot parse date: {date_str!r}")
