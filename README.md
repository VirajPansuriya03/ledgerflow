# LedgerFlow

A personal finance backend: record income and expenses, set monthly budgets, and get email summaries and alerts. Built with Django REST Framework, Celery and Redis.

Status: first version, written in January 2027.

- Each user sees only their own transactions and budgets
- Totals by category for any date range
- A daily email with the previous day's totals
- One email per month when a budget is reached, even with several workers running

## Run

```bash
git clone https://github.com/virajpansuriya1703-bit/ledgerflow.git
cd ledgerflow
pip install -r requirements.txt
export DEBUG=1
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Sign in at http://localhost:8000/admin/, then open http://localhost:8000/api/.

For the scheduled emails, start Redis and run:

```bash
docker run -d -p 127.0.0.1:6379:6379 redis:7
celery -A config worker --beat
```

Emails are printed in the worker's terminal by default.

## API

| Endpoint | Methods |
| --- | --- |
| `/api/transactions/` | list, create, read, update, delete |
| `/api/budgets/` | list, create, read, update, delete |
| `/api/summary/?start=2027-01-01&end=2027-01-31` | read (default: this month) |

## Configuration

| Variable | Default |
| --- | --- |
| `DEBUG` | `0` |
| `SECRET_KEY` | required when `DEBUG` is off |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` |
| `REDIS_URL` | `redis://localhost:6379/0` |
| `EMAIL_BACKEND` | prints to the console |
| `TIME_ZONE` | `UTC` |

## Limits

- It uses SQLite. Change `DATABASES` to run it with more than one server.
- There is one currency, and no bank import.

## Test

```bash
DEBUG=1 python manage.py test
```

## License

MIT
