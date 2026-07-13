#!/bin/bash
# Script de respaldo de la base de datos portafolio_db

DB_NOMBRE="portafolio_db"
DB_USUARIO="rubi_admin"
DB_HOST="localhost"
DB_PASSWORD="rubi#2004"

DIR_RESPALDOS="$HOME/respaldos_bd"
mkdir -p "$DIR_RESPALDOS"

FECHA=$(date +%Y%m%d_%H%M)
ARCHIVO="$DIR_RESPALDOS/${DB_NOMBRE}_${FECHA}.sql"

echo "Generando respaldo de '$DB_NOMBRE'..."
PGPASSWORD="$DB_PASSWORD" pg_dump -U "$DB_USUARIO" -h "$DB_HOST" "$DB_NOMBRE" > "$ARCHIVO"

if [ $? -eq 0 ] && [ -s "$ARCHIVO" ]; then
    echo "✅ Respaldo creado correctamente:"
    echo "   $ARCHIVO"
else
    echo "❌ Error al generar el respaldo. Revisa usuario/contraseña."
    rm -f "$ARCHIVO"
    exit 1
fi

# Para RESTAURAR: psql -U rubi_admin -h localhost -d portafolio_db < archivo.sql
