#!/bin/bash
set -e

echo "Starting PostgreSQL..."

if [ ! -s "$PGDATA/PG_VERSION" ]; then
    echo "Initializing PostgreSQL database..."
    su - postgres -c "/usr/lib/postgresql/15/bin/initdb -D $PGDATA"
    echo "host all all 0.0.0.0/0 md5" >> $PGDATA/pg_hba.conf
    echo "listen_addresses='*'" >> $PGDATA/postgresql.conf
fi

su - postgres -c "/usr/lib/postgresql/15/bin/pg_ctl -D $PGDATA start"

echo "Waiting for PostgreSQL to be ready..."
until su - postgres -c "/usr/lib/postgresql/15/bin/pg_isready -h 127.0.0.1 -p 5432"; do
    sleep 1
done

echo "Setting PostgreSQL password..."
su - postgres -c "psql -v ON_ERROR_STOP=1 -c \"ALTER USER postgres WITH PASSWORD 'postgres';\""

echo "Checking if database exists..."
DB_EXISTS=$(su - postgres -c "psql -tAc \"SELECT 1 FROM pg_database WHERE datname = 'contract_system'\"" | tr -d '[:space:]')
if [ "$DB_EXISTS" != "1" ]; then
    echo "Creating database contract_system..."
    su - postgres -c "createdb contract_system"
else
    echo "Database contract_system already exists"
fi

echo "Running database migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Seeding test data..."
python manage.py seed_data

echo "Starting web server on port 8000..."
exec gunicorn --bind 0.0.0.0:8000 contract_system.wsgi:application
