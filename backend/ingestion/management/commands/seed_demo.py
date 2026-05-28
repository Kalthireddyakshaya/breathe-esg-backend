"""
Seeds demo data: org, analyst user, and one batch per source type.
Sample data is realistic — see docs/SOURCES.md for justification.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from users.models import Organisation
from ingestion.models import IngestionBatch
from ingestion.services.normalizer import process_batch

User = get_user_model()

SAP_CSV = b"""Werks;Buchungsdatum;Material;Materialkurztext;Menge;Mengeneinheit;Nettopreis;Waehrung;Lieferant
1000;15.01.2024;MAT-10045;Dieselkraftstoff;5000;L;1,45;EUR;BP Deutschland GmbH
1000;22.01.2024;MAT-10046;Benzin;2300;L;1,52;EUR;Shell AG
2000;31.01.2024;MAT-20011;Erdgas;48000;KWH;0,08;EUR;E.ON Energie
1000;05.02.2024;MAT-10045;Dieselkraftstoff;6200;L;1,47;EUR;BP Deutschland GmbH
2000;14.02.2024;MAT-30001;Heizoel;3800;L;1,10;EUR;Total Energies
1000;28.02.2024;MAT-10045;Dieselkraftstoff;980000;L;1,45;EUR;BP Deutschland GmbH
3000;15.03.2024;MAT-40001;Bueroartikel;500;ST;2,50;EUR;Staples GmbH
"""

UTILITY_CSV = b"""Account Number,Meter ID,Billing Period Start,Billing Period End,Usage (kWh),Unit,Tariff,Site
ACC-00123,MTR-A1001,2024-01-01,2024-01-31,42350,kWh,HH-HALF-HOURLY,London HQ
ACC-00123,MTR-A1002,2024-01-01,2024-01-31,18920,kWh,NHH-STANDARD,Manchester Office
ACC-00124,MTR-B2001,2023-12-18,2024-01-17,31400,kWh,HH-HALF-HOURLY,Birmingham Plant
ACC-00123,MTR-A1001,2024-02-01,2024-02-29,39800,kWh,HH-HALF-HOURLY,London HQ
ACC-00123,MTR-A1002,2024-02-01,2024-02-29,17650,kWh,NHH-STANDARD,Manchester Office
ACC-00125,MTR-C3001,2024-01-15,2024-02-14,2800,MWh,HH-HALF-HOURLY,Data Centre
ACC-00123,MTR-A1001,2024-03-01,2024-03-31,,kWh,HH-HALF-HOURLY,London HQ
"""

TRAVEL_CSV = b"""Expense Type,Transaction Date,Amount,Currency,Merchant Name,Origin,Destination,Distance (km),Class,Nights,Employee ID,Cost Center
Airfare,2024-01-08,850.00,GBP,British Airways,LHR,JFK,,Economy,,EMP-001,CC-SALES
Airfare,2024-01-15,1200.00,GBP,Lufthansa,LHR,SIN,10841,Business,,EMP-002,CC-EXEC
Hotel,2024-01-08,320.00,USD,Marriott Times Square,,,,,3,EMP-001,CC-SALES
Taxi,2024-01-10,45.00,USD,NYC Yellow Cab,JFK,Manhattan,25,,, EMP-001,CC-SALES
Airfare,2024-02-05,420.00,GBP,EasyJet,LGW,CDG,340,Economy,,EMP-003,CC-MKTG
Train,2024-02-12,85.00,GBP,Eurostar,LHR,PAR,495,Standard,,EMP-004,CC-OPS
Hotel,2024-02-05,180.00,EUR,Ibis Paris,,,,,2,EMP-003,CC-MKTG
Car Rental,2024-03-01,210.00,GBP,Hertz,,,450,,, EMP-005,CC-OPS
Airfare,2024-03-10,650.00,GBP,BA,LHR,DXB,5500,Economy,,EMP-006,CC-SALES
"""


class Command(BaseCommand):
    help = 'Seed demo organisation, analyst user, and sample ingestion data'

    def handle(self, *args, **kwargs):
        org, _ = Organisation.objects.get_or_create(
            slug='acme-corp',
            defaults={'name': 'Acme Corporation'}
        )

        analyst, created = User.objects.get_or_create(
            username='analyst',
            defaults={
                'email': 'analyst@acme.com',
                'role': 'analyst',
                'organisation': org,
            }
        )
        if created:
            analyst.set_password('demo1234')
            analyst.save()
            self.stdout.write('Created analyst user: analyst / demo1234')
        else:
            analyst.organisation = org
            analyst.save(update_fields=['organisation'])

        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@acme.com',
                'role': 'admin',
                'organisation': org,
                'is_staff': True,
            }
        )
        if created:
            admin_user.set_password('admin1234')
            admin_user.save()
            self.stdout.write('Created admin user: admin / admin1234')

        sources = [
            (IngestionBatch.SOURCE_SAP, 'sap_export_jan_feb_2024.csv', SAP_CSV),
            (IngestionBatch.SOURCE_UTILITY, 'utility_portal_q1_2024.csv', UTILITY_CSV),
            (IngestionBatch.SOURCE_TRAVEL, 'concur_export_q1_2024.csv', TRAVEL_CSV),
        ]

        for source_type, filename, data in sources:
            batch = IngestionBatch.objects.create(
                organisation=org,
                uploaded_by=analyst,
                source_type=source_type,
                file_name=filename,
            )
            process_batch(batch, data)
            self.stdout.write(
                f'Ingested {source_type}: {batch.row_count} rows, {batch.error_count} errors'
            )

        self.stdout.write(self.style.SUCCESS('Seed complete.'))
