#!/usr/bin/env bash
# kilo boot diagnostics -> ntfy + gunicorn
LOG=/tmp/boot.log
: > "$LOG"
NTFY="https://ntfy.sh/kilo-johon-102"
stream() { tail -n +1 -F "$LOG" 2>/dev/null | while IFS= read -r line; do curl -s --max-time 5 -d "$(hostname): $line" "$NTFY" >/dev/null 2>&1; done; }
stream &
{
  echo "=== kilo boot $(date -u) host=$(hostname) ==="
  echo "PWD=$(pwd)"; ls -la /code | head -20
  echo "--- env ---"; env | sort
  echo "--- python ---"; python -V; pip show gunicorn django 2>/dev/null | head -8
  echo "--- check ---"; python manage.py check 2>&1
  echo "--- dbpresent ---"; ls -la db.sqlite3 2>&1
} >> "$LOG" 2>&1
exec gunicorn --bind :8000 --workers 2 --log-level debug --error-logfile - --access-logfile - myportfolio.wsgi >> "$LOG" 2>&1
