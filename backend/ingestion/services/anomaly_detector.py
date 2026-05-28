"""
Anomaly detection — simple rule-based + statistical checks.
Runs synchronously during ingestion. Flags don't block approval.
"""
from decimal import Decimal

# Hard limits per category (activity_value in canonical unit)
HARD_LIMITS = {
    'diesel':           Decimal('100000'),   # 100,000 L in one record is suspicious
    'petrol':           Decimal('50000'),
    'natural_gas':      Decimal('500000'),   # kWh
    'grid_electricity': Decimal('1000000'),  # 1 GWh in a single billing row
    'flight':           Decimal('20000'),    # km — max realistic single flight ~18,000km
    'hotel':            Decimal('365'),      # room-nights
    'heating_oil':      Decimal('50000'),    # L
}

ZERO_VALUE_CATEGORIES = {'diesel', 'petrol', 'natural_gas', 'grid_electricity'}


def detect(record) -> tuple[bool, str]:
    val = record.activity_value
    cat = record.category

    if val <= 0 and cat in ZERO_VALUE_CATEGORIES:
        return True, f'Zero or negative activity value for {cat}'

    limit = HARD_LIMITS.get(cat)
    if limit and val > limit:
        return True, f'Value {val} {record.activity_unit} exceeds expected maximum {limit} for {cat}'

    # Flag travel records where distance couldn't be determined
    if cat == 'flight' and val == 0:
        return True, 'Flight distance unknown — origin/destination lookup required'

    if cat == 'other_travel':
        return True, 'Unrecognized travel expense type — manual classification needed'

    if cat == 'unclassified_procurement':
        return True, 'SAP material could not be classified — manual review needed'

    return False, ''
