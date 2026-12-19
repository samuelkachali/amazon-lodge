# Amazon Lodge · Jenda, Malawi

A small, server-rendered Django site for accommodation discovery and reservation/contact enquiries. The site uses the supplied original lodge photography from `assets/images/` directly through Django's development static-file finder. The design comps in `assets/` remain unchanged.

Room rates and guestbook copy are sample demonstration content. Reservation requests are stored in the local SQLite database, do not check live availability, do not confirm a stay and do not collect payment. Contact messages are saved locally and are not emailed.

## Run locally

Python 3.13 and Django 5.2 are supported.

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Visit http://127.0.0.1:8000/. The SQLite database is created as `db.sqlite3` in this folder.

## Checks and tests

```powershell
python manage.py check
python manage.py test
```

This is a local development configuration. Set a secure secret key, turn off debug mode and configure deployment hosts before production use.
