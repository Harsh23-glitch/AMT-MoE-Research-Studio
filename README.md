# AMT-MoE Research Studio

Research demonstration only. Do not enter clinical records or personal health information. Inference is disabled.

## Local containers

Create a root .env file (ignored by Git) with POSTGRES_PASSWORD, DATABASE_URL and JWT_SECRET. Use a random URL-safe database password and a random JWT secret of at least 32 characters. DATABASE_URL must use postgresql+psycopg://research:<password>@db:5432/research.

Run:
```sh
docker compose up --build -d
docker compose exec backend python init_db.py --username researcher --role researcher
```
Enter a unique password when prompted. Open http://localhost:8080 and http://localhost:8000/docs.

## Tests

From backend: install requirements-dev.txt and run python -m pytest -q. Without TEST_DATABASE_URL, authentication tests use in-memory SQLite. With it, use only a disposable PostgreSQL test database: the tests create and drop tables. Never use a production database.

From frontend: npm install && npm run build.

GitHub Actions runs the backend tests with a disposable PostgreSQL service, frontend build and container builds.

## Hosting

- Vercel: import repository, select frontend as root, set VITE_API_URL to HTTPS backend URL.
- Railway: select backend as root, use Dockerfile and /health. Set DATABASE_URL and JWT_SECRET in service variables, and ALLOWED_ORIGINS to the exact HTTPS frontend origin.
- PostgreSQL: provision a dedicated database, require TLS for hosted connections and use a restricted account. Run init_db.py from a trusted backend environment to initialize schema and provision an account.
- Verify CI and deployed health before enabling access. Configure rate limiting, audit logging, migrations, backups and security review before any non-demo use.

Deployment is manual until hosting accounts are connected and configured. No secrets or patient data belong in this repository.
