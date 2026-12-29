# Phase 1 – Environment setup

Local snapshot for the banking data lakehouse on macOS 26.6.2 (arm64).
These are installed versions. Running services were not checked.

| Software | Version |
| --- | --- |
| Python (Homebrew and project venv) | 3.15.3 |
| pip (both environments) | 26.3 |
| Oracle JDK | 21.0.2 LTS |
| Apache Spark | 4.1.1 |
| Hadoop build target for Spark | 3.4.2 |
| Scala library bundled with Spark | 2.13.17 |
| AWS CLI | 2.44.8 |
| Docker Desktop | 4.61.0 |
| Docker CLI | 29.2.1 |
| Docker Compose | 5.0.2 |
| Git | 2.52.0 |
| Homebrew | 7.0.23 |
| Visual Studio Code | 1.108.0 |
| Postgres.app | 2.7.3 |
| PostgreSQL server binary (Postgres.app) | 16.3 |
| psql client (Homebrew) | 14.15 |
| kubectl client | 1.34.1 |
| Kustomize (kubectl) | 5.7.1 |
| Postman | 11.58.4 |
| Postman Agent | 0.4.25 |

## Project virtual environment

The customer generator uses Faker and pandas. The table includes all installed
packages, including indirect dependencies. PySpark is absent from this venv.

| Package | Version |
| --- | --- |
| altair | 6.4.0 |
| anyio | 4.16.0 |
| attrs | 26.1.0 |
| boto3 | 1.45.8 |
| botocore | 1.45.8 |
| certifi | 2026.11.20 |
| cffi | 2.1.1 |
| charset-normalizer | 3.5.3 |
| click | 8.5.1 |
| cryptography | 51.0.1 |
| Faker | 40.83.0 |
| h11 | 0.16.0 |
| idna | 3.22 |
| iniconfig | 2.3.1 |
| itsdangerous | 2.2.0 |
| Jinja2 | 3.1.6 |
| jmespath | 1.1.0 |
| jsonschema | 4.26.0 |
| jsonschema-specifications | 2025.9.1 |
| MarkupSafe | 3.0.4 |
| narwhals | 2.31.0 |
| numpy | 2.5.5 |
| oracledb | 26.2.0 |
| packaging | 26.4 |
| pandas | 3.1.2 |
| pillow | 13.0.0 |
| pip | 26.3 |
| pluggy | 1.7.0 |
| protobuf | 7.37.1 |
| pyarrow | 26.0.1 |
| pycparser | 3.12 |
| pydeck | 0.9.4 |
| Pygments | 2.21.1 |
| pytest | 9.2.0 |
| python-dateutil | 4.0.0 |
| python-dotenv | 1.2.4 |
| python-multipart | 0.0.37 |
| PyYAML | 6.0.5 |
| referencing | 0.37.0 |
| requests | 2.34.2 |
| rpds-py | 2026.12.2 |
| s3transfer | 0.19.5 |
| starlette | 1.11.2 |
| streamlit | 1.69.0 |
| typing_extensions | 4.16.0 |
| tzdata | 2026.6 |
| urllib3 | 2.8.1 |
| uvicorn | 0.58.0 |
| watchdog | 7.1.1 |
| websockets | 17.4 |
