from flask import Flask, jsonify, request
from flask_cors import CORS
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)
CORS(app)

def conectar_db():
    return psycopg2.connect(
        host="localhost",
        user="rubi",
        password="rubi#2004",  
        database="db_personas"
    )

@app.route('/api/personas', methods=['GET', 'POST'])
def manejar_personas():
    if request.method == 'GET':
        try:
            conexion = conectar_db()
            cursor = conexion.cursor(cursor_factory=RealDictCursor)
            cursor.execute("SELECT * FROM personas")
            resultados = cursor.fetchall()
            cursor.close()
            conexion.close()
            return jsonify(resultados), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    elif request.method == 'POST':
        try:
            datos = request.json
            nombre = datos.get('nombre')
            primer_apellido = datos.get('primer_apellido')
            segundo_apellido = datos.get('segundo_apellido')

            conexion = conectar_db()
            cursor = conexion.cursor()
            cursor.execute(
                "INSERT INTO personas (nombre, primer_apellido, segundo_apellido) VALUES (%s, %s, %s)",
                (nombre, primer_apellido, segundo_apellido)
            )
            conexion.commit()
            cursor.close()
            conexion.close()
            return jsonify({"mensaje": "Persona guardada con éxito"}), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(port=9115, debug=True)
