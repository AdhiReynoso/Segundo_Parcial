from flask import Flask, jsonify
from flask_cors import CORS
import mysql.connector # O la librería de tu base de datos

app = Flask(__name__)
CORS(app)

def conectar_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="tu_password",
        database="db_productos" # Base de datos o tabla específica
    )

@app.route('/api/productos', methods=['GET'])
def get_productos():
    try:
        conexion = conectar_db()
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("SELECT * FROM productos")
        resultados = cursor.fetchall()
        cursor.close()
        conexion.close()
        return jsonify(resultados)
    except Exception as e:
        # Si la base de datos de productos falla, responde con un error controlado
        return jsonify({"error": "No se pudo conectar a la base de datos de productos"}), 500

if __name__ == '__main__':
    app.run(port=9115, debug=True)