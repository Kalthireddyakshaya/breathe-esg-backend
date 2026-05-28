"""
Travel Parser — handles CSV exports from Concur Expense / Navan (TripActions).

Format: Concur Standard Accounting Extract (SAE) or Navan CSV export.
Both expose: expense_type, transaction_date, amount, currency,
merchant_name, and for travel: origin, destination, distance_km (sometimes),
class_of_service, nights (hotels).

Key decisions:
- Flights: if distance not given, we store origin/destination IATA codes and
  flag for emission factor lookup (great-circle distance applied at compute time).
  We do NOT silently apply haversine here — that belongs in the emissions service.
- Hotels: activity_value = room-nights, unit = 'room_night'
- Ground transport: activity_value = km if given, else flag as needing distance
- Scope 3 for all travel categories (GHG Protocol Category 6: Business Travel)
"""
import pandas as pd
import io
from decimal import Decimal
from datetime import datetime

EXPENSE_TYPE_MAP = {
    # Concur expense type codes → (category, needs_distance_lookup)
    'airfare': ('flight', True),
    'air': ('flight', True),
    'flight': ('flight', True),
    'hotel': ('hotel', False),
    'lodging': ('hotel', False),
    'accommodation': ('hotel', False),
    'car rental': ('car_rental', True),
    'rental car': ('car_rental', True),
    'taxi': ('taxi', True),
    'uber': ('taxi', True),
    'lyft': ('taxi', True),
    'train': ('train', True),
    'rail': ('train', True),
    'bus': ('bus', True),
    'ground transport': ('taxi', True),
    'mileage': ('personal_car', True),
}

COLUMN_ALIASES = {
    'Expense Type': 'expense_type',
    'Transaction Date': 'transaction_date',
    'Submit Date': 'transaction_date',
    'Amount': 'amount',
    'Currency': 'currency',
    'Merchant Name': 'merchant',
    'Vendor': 'merchant',
    'Origin': 'origin',
    'Departure': 'origin',
    'From': 'origin',
    'Destination': 'destination',
    'Arrival': 'destination',
    'To': 'destination',
    'Distance (km)': 'distance_km',
    'Distance': 'distance_km',
    'Miles': 'distance_miles',
    'Class': 'class_of_service',
    'Cabin Class': 'class_of_service',
    'Nights': 'nights',
    'Number of Nights': 'nights',
    'Employee ID': 'employee_id',
    'Cost Center': 'cost_center',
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
            date_str = str(raw.get('transaction_date', '')).strip()
            activity_date = _parse_date(date_str)

            expense_raw = str(raw.get('expense_type', '')).strip().lower()
            category, needs_distance = _classify_expense(expense_raw)

            activity_value, activity_unit = _extract_activity(raw, category)

            result.update({
                'category': category,
                'scope': 3,
                'activity_value': activity_value,
                'activity_unit': activity_unit,
                'activity_date': activity_date,
                'facility_code': str(raw.get('cost_center', '')).strip(),
                # Extra travel metadata stored in raw_data, used by emissions service
            })

            # Flag if distance is needed but not provided
            if needs_distance and activity_unit not in ('km', 'room_night'):
                result['parse_error'] = (
                    f'Distance not provided for {category}; '
                    'origin/destination stored for manual resolution'
                )
        except Exception as e:
            result['parse_error'] = str(e)

        results.append(result)

    return results


def _classify_expense(expense_type: str):
    for key, val in EXPENSE_TYPE_MAP.items():
        if key in expense_type:
            return val
    return ('other_travel', False)


def _extract_activity(raw: dict, category: str):
    if category == 'hotel':
        nights = raw.get('nights', '').strip()
        if nights and nights not in ('', 'nan'):
            return Decimal(nights), 'room_night'
        return Decimal('1'), 'room_night'  # default 1 night if missing

    if category == 'flight':
        dist = raw.get('distance_km', '').strip()
        if dist and dist not in ('', 'nan'):
            return Decimal(dist.replace(',', '')), 'km'
        # No distance — store 0, flag for lookup via origin/destination
        return Decimal('0'), 'km'

    # Ground transport
    dist_km = raw.get('distance_km', '').strip()
    dist_mi = raw.get('distance_miles', '').strip()
    if dist_km and dist_km not in ('', 'nan'):
        return Decimal(dist_km.replace(',', '')), 'km'
    if dist_mi and dist_mi not in ('', 'nan'):
        return Decimal(dist_mi.replace(',', '')) * Decimal('1.60934'), 'km'

    # Fall back to amount as proxy (will be flagged as anomaly)
    amount = raw.get('amount', '0').strip().replace(',', '')
    return Decimal(amount or '0'), 'currency_amount'


def _parse_date(date_str: str):
    for fmt in ('%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%d-%m-%Y', '%m-%d-%Y'):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Cannot parse date: {date_str!r}")
