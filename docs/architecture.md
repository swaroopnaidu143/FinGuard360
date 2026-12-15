# FinGuard 360 Architecture

## System overview

FinGuard 360 is a financial transaction monitoring,
fraud detection and risk analytics portfolio platform.

```mermaid
flowchart TD
    A[Browser] --> B[React TypeScript Frontend]
    B --> C[Nginx Reverse Proxy]
    C --> D[FastAPI Backend]
    D --> E[JWT Authentication and RBAC]
    D --> F[Transaction Services]
    D --> G[Fraud Prediction Engine]
    D --> H[Risk and Reconciliation Services]
    F --> I[(PostgreSQL)]
    H --> I
    G --> J[Trained ML Artifact]
```

## Technology stack

- Python 3.12
- FastAPI
- SQLAlchemy and Alembic
- PostgreSQL 17
- React and TypeScript
- Vite and Nginx
- Scikit-learn and XGBoost
- Docker and Docker Compose
- GitHub Actions
- JWT and Argon2

## Data architecture

PaySim synthetic financial transactions are used for
offline model development and evaluation.

The operational database stores application transactions,
risk assessments, fraud alerts and reconciliation records.

Historical training records are separate from operational
demo transactions.

## Security

- Password hashing
- JWT authentication
- Role-based access control
- Session revocation
- Environment-based secrets
- Private Docker database networking

## Limitations

This is a portfolio and development system, not a
certified production banking platform.

Synthetic dataset performance does not establish
real-world financial fraud detection effectiveness.