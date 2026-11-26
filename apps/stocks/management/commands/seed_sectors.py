from django.core.management.base import BaseCommand

from apps.stocks.models import Sector

SECTORS = [
    "Commercial Banks",
    "Development Banks",
    "Finance",
    "Microfinance",
    "Life Insurance",
    "Non-Life Insurance",
    "Hydropower",
    "Manufacturing and Processing",
    "Hotels and Tourism",
    "Investment",
    "Trading",
    "Others",
]


class Command(BaseCommand):
    help = "Create the default sectors"

    def handle(self, *args, **options):
        for name in SECTORS:
            _, created = Sector.objects.get_or_create(name=name)
            self.stdout.write(f"{'Created' if created else 'Exists'}: {name}")

# It is safe to run again, because get_or_create never makes duplicates.