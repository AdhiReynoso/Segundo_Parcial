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
        database="db_productos"
    )

@app.route('/api/productos', methods=['GET', 'POST'])
def manejar_productos():
    if request.method == 'GET':
        try:
            conexion = conectar_db()
            cursor = conexion.cursor(cursor_factory=RealDictCursor)
            cursor.execute("SELECT * FROM productos")
            resultados = cursor.fetchall()
            cursor.close()
            conexion.close()
            return jsonify(resultados), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    elif request.method == 'POST':
        try:
            datos = request.json
            nombre = datos.get('nombre_producto')
            precio = datos.get('precio')

            conexion = conectar_db()
            cursor = conexion.cursor()
            cursor.execute(
                "INSERT INTO productos (nombre_producto, precio) VALUES (%s, %s)",
                (nombre, precio)
            )
            conexion.commit()
            cursor.close()
            conexion.close()
            return jsonify({"mensaje": "Producto guardado con éxito"}), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(port=9215, debug=True)
