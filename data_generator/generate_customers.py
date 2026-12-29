from faker import Faker
import pandas as pd
import random
from datetime import datetime
from pathlib import Path

fake = Faker("en_IN")
Faker.seed(42)
random.seed(42)

customers = []

for i in range(1, 10001):
    customers.append({
        "customer_id": f"C{i:06d}",
        "customer_name": fake.name(),
        "date_of_birth": fake.date_of_birth(
            minimum_age=18,
            maximum_age=75
        ),
        "city": fake.city(),
        "email": f"customer{i}@example.com",
        "kyc_status": random.choice([
            "VERIFIED", "PENDING"
        ]),
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    })

Path("data/raw").mkdir(parents=True, exist_ok=True)

df = pd.DataFrame(customers)

df.to_csv(
    "data/raw/customers.csv",
    index=False
)

print("Customer data generated:", len(df))

