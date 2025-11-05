import sqlite3
import json

DB = 'db.sqlite3'
con = sqlite3.connect(DB)
cur = con.cursor()

cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
all_tables = [r[0] for r in cur.fetchall()]

cur.execute("SELECT app, name FROM django_migrations ORDER BY app, name")
mig_rows = cur.fetchall()

print('Tables in DB:')
print(json.dumps(all_tables, indent=2))
print('\nMigrations recorded (app, name):')
for app, name in mig_rows:
    print(app, name)

# show whether 'sessions' table exists
print('\nDoes sessions table exist?', 'sessions' in all_tables)
# show migrations for sessions
print('\nMigrations for sessions:')
for app, name in mig_rows:
    if app == 'sessions':
        print(' -', name)

con.close()