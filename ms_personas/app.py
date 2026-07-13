from flask import Flask, jsonify
from flask_cors import CORS
import mysql.connector

app = Flask(__name__)
CORS(app)

def conectar_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="tu_password",
        database="db_personas" # Base de datos o tabla aislada
    )

@app.route('/api/personas', methods=['GET'])
def get_personas():
    try:
        conexion = conectar_db()
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("SELECT * FROM personas")
        resultados = cursor.fetchall()
        cursor.close()
        conexion.close()
        return jsonify(resultados)
    except Exception as e:
        # Si esta base de datos cae, solo afecta a este microservicio
        return jsonify({"error": "No se pudo conectar a la base de datos de personas"}), 500

if __name__ == '__main__':
    app.run(port=9215, debug=True)