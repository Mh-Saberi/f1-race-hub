# F1 Race Hub

A Django-based F1 platform: standings, results, drivers, teams, Learn F1, predictions and quizzes.

## Setup (Windows)

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
docker compose up -d
python manage.py migrate
python manage.py runserver
```

Edit `.env` and set your own `SECRET_KEY` and `DB_PASSWORD`.