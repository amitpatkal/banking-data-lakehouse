"""Generate synthetic customer profiles for the local banking extract."""

from datetime import datetime, timedelta
from pathlib import Path
from random import Random

import pandas as pd
from faker import Faker

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
START = datetime(2025, 1, 1)


def generate_customers(count=10_000, seed=42):
    fake = Faker("en_IN")
    fake.seed_instance(seed)
    rng = Random(seed)
    customers = []
    for i in range(1, count + 1):
        created = START - timedelta(seconds=rng.randint(86400, 3 * 365 * 86400))
        # Keep customers adults at onboarding and at most 75 at year end.
        dob = fake.date_between_dates(
            date_start=datetime(1950, 1, 1).date(),
            date_end=created.date().replace(year=created.year - 18, day=min(created.day, 28)),
        )
        verified = rng.random() < 0.95
        customers.append({
            "customer_id": f"C{i:06d}",
            "customer_name": fake.name(),
            "date_of_birth": dob,
            "city": fake.city(),
            "email": f"customer{i}@example.com",
            "kyc_status": "VERIFIED" if verified else "PENDING",
            "created_at": created,
            "updated_at": created + timedelta(hours=1) if verified else created,
        })
    return pd.DataFrame(customers)


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    customers = generate_customers()
    customers.to_csv(RAW / "customers.csv", index=False)
    print("Customer data generated:", len(customers))
