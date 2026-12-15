# FinGuard 360

### Intelligent Financial Transaction, Fraud Detection
### and Risk Analytics Platform

FinGuard 360 is a full-stack financial intelligence
platform integrating machine learning, secure REST APIs,
transaction monitoring and operational analytics.

## Core capabilities

- Financial transaction management
- Machine learning fraud prediction
- Risk assessment and fraud alerts
- Transaction reconciliation
- Interactive financial dashboards
- CSV export
- JWT authentication and role-based access control
- PostgreSQL persistence
- Docker-based application deployment

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Recharts |
| Backend | Python, FastAPI, SQLAlchemy |
| Database | PostgreSQL, Alembic |
| Machine Learning | Pandas, NumPy, Scikit-learn, XGBoost |
| Security | JWT, Argon2, RBAC |
| Infrastructure | Docker, Docker Compose, Nginx |
| CI | GitHub Actions |

## Machine learning

The model development pipeline uses the PaySim
synthetic financial transaction dataset.

- Dataset: 6,362,620 synthetic transactions
- Fraud-labelled transactions: 8,213
- Chronological training, validation and test splitting
- Class imbalance handling
- Validation-based threshold selection
- Held-out test evaluation

### Held-out synthetic test results

| Metric | Result |
|---|---:|
| Accuracy | 99.996% |
| Precision | 100.00% |
| Recall | 99.08% |
| F1 score | 99.54% |
| ROC-AUC | 0.999997 |

These results apply only to the evaluated synthetic
dataset. They are not guarantees of real-world performance.

## Local Docker setup

Prerequisites:

- Docker Desktop or Docker Engine with Compose
- Python 3.12 for environment initialization
- Trusted trained model artifact

Generate local environment secrets:

```bash
python scripts/setup_docker_env.py
```

Place the trained model and its required metadata under:

```text
artifacts/models/
```

Verify the artifact against docs/model_manifest.json.

Build and start the application:

```bash
docker compose --env-file .env.docker up -d --build --wait
```

Application:

- Frontend: http://localhost:8080
- Swagger: http://localhost:8080/docs
- Health: http://localhost:8080/api/v1/health

A fresh database requires administrator initialization.
The existing local-to-Docker transfer script is intended
for the original development environment.

## Stop the application

```bash
docker compose --env-file .env.docker stop
```

## Architecture

See [Architecture documentation](docs/architecture.md).

## Dataset

PaySim Synthetic Financial Datasets for Fraud Detection:

https://www.kaggle.com/datasets/ealaxi/paysim1

The original dataset is not included in this repository.

## Security and limitations

Do not commit environment files, credentials, access
tokens, password hashes or private financial information.

This project is intended for educational and portfolio
purposes. It is not certified for production banking use.

## Author

Palli Satya Swaroop Naidu

GitHub: https://github.com/swaroopnaidu143