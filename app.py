from flask import Flask, render_template, request, jsonify
import psycopg2
import psycopg2.extras
import requests
import re
import time

app = Flask(__name__)
app.secret_key = 'tu_llave_secreta_para_sesiones'

# ============================================================
# CONFIGURACIÓN DE MARKETDATA.APP (fuente principal de precios)
# Pega aquí tu token personal. NUNCA lo compartas ni lo subas a GitHub.
# ============================================================
MARKETDATA_TOKEN = "U25NU0pCdWJkbWJKbm05ZFdTWnN0NWp0SlVrN2tuTndMQ0gyUDNDWGJvaz0"

API_QUOTE = "https://api.marketdata.app/v1/stocks/quotes/{symbol}/"
API_BULK = "https://api.marketdata.app/v1/stocks/bulkquotes/"

# Servidor de la escuela: queda como RESPALDO si la API pública fallara
MARKETDATA_ESCUELA_URL = "http://200.68.183.168:3000/api/stocks"

# ============================================================
# CATÁLOGO LOCAL DE SÍMBOLOS para las sugerencias de "similares".
# La API pública no tiene un endpoint que liste todos los símbolos,
# así que las sugerencias salen de este catálogo (sin gastar peticiones)
# y los PRECIOS sí se consultan en vivo a MarketData.app.
# Si el usuario escribe un símbolo exacto que NO esté aquí,
# la app lo consulta directo a la API: cualquier símbolo de EE.UU. funciona.
# ============================================================
CATALOGO_TICKERS = {
    "AAPL": "Apple Inc.", "MSFT": "Microsoft Corp.", "GOOGL": "Alphabet (Google)",
    "AMZN": "Amazon.com Inc.", "META": "Meta Platforms", "TSLA": "Tesla Inc.",
    "NVDA": "NVIDIA Corp.", "AMD": "Advanced Micro Devices", "INTC": "Intel Corp.",
    "IBM": "IBM Corp.", "ORCL": "Oracle Corp.", "CRM": "Salesforce Inc.",
    "ADBE": "Adobe Inc.", "NFLX": "Netflix Inc.", "DIS": "Walt Disney Co.",
    "PYPL": "PayPal Holdings", "UBER": "Uber Technologies", "ABNB": "Airbnb Inc.",
    "SHOP": "Shopify Inc.", "SPOT": "Spotify Technology", "SNAP": "Snap Inc.",
    "PINS": "Pinterest Inc.", "COIN": "Coinbase Global", "HOOD": "Robinhood Markets",
    "PLTR": "Palantir Technologies", "SNOW": "Snowflake Inc.", "CRWD": "CrowdStrike",
    "ZM": "Zoom Communications", "DDOG": "Datadog Inc.", "NET": "Cloudflare Inc.",
    "MDB": "MongoDB Inc.", "ROKU": "Roku Inc.", "PANW": "Palo Alto Networks",
    "NOW": "ServiceNow Inc.", "INTU": "Intuit Inc.", "TXN": "Texas Instruments",
    "QCOM": "Qualcomm Inc.", "AVGO": "Broadcom Inc.", "MU": "Micron Technology",
    "AMAT": "Applied Materials", "ASML": "ASML Holding", "TSM": "Taiwan Semiconductor",
    "BABA": "Alibaba Group", "JD": "JD.com Inc.", "PDD": "PDD Holdings",
    "NIO": "NIO Inc.", "XPEV": "XPeng Inc.", "LI": "Li Auto Inc.",
    "RIVN": "Rivian Automotive", "LCID": "Lucid Group", "F": "Ford Motor Co.",
    "GM": "General Motors", "TM": "Toyota Motor Corp.", "HMC": "Honda Motor Co.",
    "NSANY": "Nissan Motor Co.", "V": "Visa Inc.", "MA": "Mastercard Inc.",
    "AXP": "American Express", "JPM": "JPMorgan Chase", "BAC": "Bank of America",
    "WFC": "Wells Fargo", "C": "Citigroup Inc.", "GS": "Goldman Sachs",
    "MS": "Morgan Stanley", "KO": "Coca-Cola Co.", "PEP": "PepsiCo Inc.",
    "MCD": "McDonald's Corp.", "SBUX": "Starbucks Corp.", "CMG": "Chipotle Mexican Grill",
    "YUM": "Yum! Brands", "WMT": "Walmart Inc.", "COST": "Costco Wholesale",
    "TGT": "Target Corp.", "HD": "Home Depot", "LOW": "Lowe's Companies",
    "NKE": "Nike Inc.", "LULU": "Lululemon Athletica", "PG": "Procter & Gamble",
    "JNJ": "Johnson & Johnson", "PFE": "Pfizer Inc.", "MRNA": "Moderna Inc.",
    "ABBV": "AbbVie Inc.", "LLY": "Eli Lilly and Co.", "UNH": "UnitedHealth Group",
    "CVS": "CVS Health", "XOM": "Exxon Mobil", "CVX": "Chevron Corp.",
    "BP": "BP plc", "SHEL": "Shell plc", "T": "AT&T Inc.",
    "VZ": "Verizon Communications", "TMUS": "T-Mobile US", "CMCSA": "Comcast Corp.",
    "BA": "Boeing Co.", "LMT": "Lockheed Martin", "GE": "GE Aerospace",
    "CAT": "Caterpillar Inc.", "DE": "Deere & Co.", "MMM": "3M Co.",
    "HON": "Honeywell International", "UPS": "United Parcel Service", "FDX": "FedEx Corp.",
    "DAL": "Delta Air Lines", "UAL": "United Airlines", "AAL": "American Airlines",
    "LUV": "Southwest Airlines", "MAR": "Marriott International", "HLT": "Hilton Worldwide",
    "GME": "GameStop Corp.", "AMC": "AMC Entertainment",
    "SPY": "ETF S&P 500 (SPDR)", "QQQ": "ETF Nasdaq 100 (Invesco)",
    "DIA": "ETF Dow Jones (SPDR)", "VOO": "ETF S&P 500 (Vanguard)",
    "VTI": "ETF Mercado Total (Vanguard)", "IWM": "ETF Russell 2000 (iShares)",
}

# Caché de precios por símbolo: {simbolo: (precio, timestamp)}.
# Ahorra peticiones de tu cuota y acelera las respuestas.
_cache_precios = {}
CACHE_SEGUNDOS = 60
_fuente_actual = None

ETIQUETAS_FUENTE = {
    "publica": "API MarketData.app",
    "escuela": "Servidor de la escuela",
    None: "Sin conexión",
}


def fuente_actual():
    return ETIQUETAS_FUENTE.get(_fuente_actual, "Sin conexión")


def get_db_connection():
    conn = psycopg2.connect(
        host="localhost",
        database="portafolio_db",
        user="rubi_admin",
        password="rubi#2004"
    )
    return conn


def obtener_usuario_publico(cur):
    """Sin login, todos los portafolios se asocian a un usuario interno 'publico'
    para respetar la llave foránea usuario_id de la tabla portafolios."""
    cur.execute("SELECT id FROM usuarios WHERE username = 'publico';")
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(
        "INSERT INTO usuarios (username, password_hash) VALUES ('publico', 'sin_login') RETURNING id;"
    )
    return cur.fetchone()[0]


def _headers_publica():
    return {"Authorization": f"Bearer {MARKETDATA_TOKEN}"} if MARKETDATA_TOKEN else {}


def _extraer_precio(data, index):
    """Toma el mejor precio disponible de la respuesta: ask, y si el mercado
    está cerrado y el ask viene en 0, usa mid o last."""
    for campo in ("ask", "mid", "last"):
        valores = data.get(campo)
        if valores and index < len(valores) and valores[index]:
            return float(valores[index])
    return None


def _quote_individual(sym):
    """Cotiza UN símbolo con el endpoint individual. Devuelve el precio o None."""
    try:
        r = requests.get(API_QUOTE.format(symbol=sym), headers=_headers_publica(), timeout=6)
        if r.status_code in (200, 203):
            d = r.json()
            if d.get("s") == "ok":
                return _extraer_precio(d, 0)
        else:
            print(f"MarketData.app rechazó {sym}: HTTP {r.status_code} -> {r.text[:200]}")
    except Exception as e:
        print(f"Aviso: fallo al cotizar {sym} ({e})")
    return None


def _consultar_api_publica(simbolos):
    """Consulta MarketData.app. Intenta bulkquotes (1 petición para varios símbolos);
    si el plan no lo permite o falla, cae a consultas individuales.
    Respuestas 200 y 203 son válidas (la 203 viene de su caché)."""
    precios = {}
    if len(simbolos) == 1:
        p = _quote_individual(simbolos[0])
        if p:
            precios[simbolos[0]] = p
        return precios

    try:
        r = requests.get(API_BULK, params={"symbols": ",".join(simbolos)},
                         headers=_headers_publica(), timeout=8)
        if r.status_code in (200, 203):
            d = r.json()
            if d.get("s") == "ok" and isinstance(d.get("symbol"), list):
                for i, sym in enumerate(d["symbol"]):
                    p = _extraer_precio(d, i)
                    if p:
                        precios[sym] = p
        else:
            print(f"MarketData.app rechazó bulkquotes: HTTP {r.status_code} -> {r.text[:200]}")
    except Exception as e:
        print(f"Aviso: bulkquotes sin respuesta ({e})")

    # Si el bulk no dio nada (p. ej. plan sin bulkquotes), vamos uno por uno
    if not precios:
        print("Bulkquotes no disponible: consultando símbolo por símbolo...")
        for sym in simbolos[:6]:  # tope para cuidar la cuota
            p = _quote_individual(sym)
            if p:
                precios[sym] = p
    return precios


def _consultar_servidor_escuela(simbolos):
    """Respaldo: el servidor de la escuela entrega todos sus símbolos de golpe."""
    precios = {}
    try:
        r = requests.get(MARKETDATA_ESCUELA_URL, timeout=4)
        d = r.json()
        if d and d.get("s") == "ok" and isinstance(d.get("symbol"), list):
            for i, sym in enumerate(d["symbol"]):
                if sym in simbolos:
                    precios[sym] = float(d["ask"][i])
    except Exception as e:
        print(f"Aviso: servidor de la escuela sin respuesta ({e})")
    return precios


def obtener_precios(simbolos):
    """Devuelve {simbolo: precio} para la lista pedida.
    1) Sirve de la caché lo que siga fresco (60 s).
    2) Lo que falte lo pide a la API pública de MarketData.app (fuente principal).
    3) Si la pública falla, intenta el servidor de la escuela (respaldo)."""
    global _fuente_actual
    simbolos = [s.upper().strip() for s in simbolos if s]
    ahora = time.time()
    resultado = {}
    faltantes = []

    for sym in simbolos:
        cacheado = _cache_precios.get(sym)
        if cacheado and (ahora - cacheado[1]) < CACHE_SEGUNDOS:
            resultado[sym] = cacheado[0]
        else:
            faltantes.append(sym)

    if faltantes:
        nuevos = _consultar_api_publica(faltantes)
        if nuevos:
            _fuente_actual = "publica"
        else:
            nuevos = _consultar_servidor_escuela(faltantes)
            if nuevos:
                _fuente_actual = "escuela"
            elif not resultado:
                _fuente_actual = None
        for sym, p in nuevos.items():
            _cache_precios[sym] = (p, ahora)
            resultado[sym] = p

    return resultado


def parece_simbolo(texto):
    """Un ticker de EE.UU.: 1 a 6 letras (admite punto, ej. BRK.B)."""
    return bool(re.fullmatch(r"[A-Z]{1,6}(\.[A-Z])?", texto))


@app.route('/')
def index():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("SELECT * FROM portafolios ORDER BY id DESC;")
    portafolios_raw = cur.fetchall()

    # Primero reunimos los activos y las ventas de todos los portafolios...
    datos = []
    simbolos_en_cartera = set()
    for p in portafolios_raw:
        # Posiciones actuales (lo comprado que aún se conserva)
        cur.execute("""
            SELECT simbolo,
                   SUM(CASE WHEN tipo_operacion = 'COMPRA' THEN cantidad ELSE -cantidad END) as cantidad_total,
                   SUM(CASE WHEN tipo_operacion = 'COMPRA' THEN cantidad * precio_operacion ELSE 0 END) /
                   NULLIF(SUM(CASE WHEN tipo_operacion = 'COMPRA' THEN cantidad ELSE 0 END), 0) as precio_promedio
            FROM transacciones
            WHERE portafolio_id = %s
            GROUP BY simbolo
            HAVING SUM(CASE WHEN tipo_operacion = 'COMPRA' THEN cantidad ELSE -cantidad END) > 0;
        """, (p['id'],))
        activos_raw = cur.fetchall()

        # Promedio de compra por símbolo (para comparar contra el precio de venta)
        cur.execute("""
            SELECT simbolo,
                   SUM(cantidad * precio_operacion) / NULLIF(SUM(cantidad), 0) as prom
            FROM transacciones
            WHERE portafolio_id = %s AND tipo_operacion = 'COMPRA'
            GROUP BY simbolo;
        """, (p['id'],))
        promedios_compra = {row['simbolo']: float(row['prom']) for row in cur.fetchall() if row['prom'] is not None}

        # Historial de ventas realizadas
        cur.execute("""
            SELECT simbolo, cantidad, precio_operacion, fecha
            FROM transacciones
            WHERE portafolio_id = %s AND tipo_operacion = 'VENTA'
            ORDER BY fecha DESC;
        """, (p['id'],))
        ventas_raw = cur.fetchall()

        datos.append((p, activos_raw, promedios_compra, ventas_raw))
        for ac in activos_raw:
            simbolos_en_cartera.add(ac['simbolo'])

    cur.close()
    conn.close()

    # ...y pedimos TODOS sus precios en una sola consulta a la API (con caché)
    precios = obtener_precios(list(simbolos_en_cartera)) if simbolos_en_cartera else {}

    portafolios = []
    ganancia_consolidada = 0.0
    for p, activos_raw, promedios_compra, ventas_raw in datos:
        # --- Tabla de COMPRAS (posiciones actuales, ganancia no realizada) ---
        activos = []
        ganancia_cartera = 0.0
        for ac in activos_raw:
            simbolo = ac['simbolo']
            cantidad = float(ac['cantidad_total'])
            precio_compra = float(ac['precio_promedio'])
            precio_actual = float(precios.get(simbolo, precio_compra))

            ganancia = (precio_actual - precio_compra) * cantidad
            ganancia_cartera += ganancia
            activos.append({
                'simbolo': simbolo,
                'cantidad': round(cantidad, 4),
                'precio_compra': round(precio_compra, 4),
                'precio_actual': round(precio_actual, 4),
                'ganancia': round(ganancia, 2)
            })

        # --- Tabla de VENTAS (ganancia o pérdida REALIZADA al vender) ---
        ventas = []
        ganancia_realizada = 0.0
        for v in ventas_raw:
            simbolo = v['simbolo']
            cantidad = float(v['cantidad'])
            precio_venta = float(v['precio_operacion'])
            prom_compra = promedios_compra.get(simbolo, precio_venta)

            ganancia = (precio_venta - prom_compra) * cantidad
            ganancia_realizada += ganancia
            ventas.append({
                'simbolo': simbolo,
                'cantidad': round(cantidad, 4),
                'precio_compra': round(prom_compra, 4),
                'precio_venta': round(precio_venta, 4),
                'ganancia': round(ganancia, 2),
                'fecha': v['fecha'].strftime('%d/%m/%Y %H:%M') if v['fecha'] else '—'
            })

        ganancia_total = ganancia_cartera + ganancia_realizada
        ganancia_consolidada += ganancia_total
        portafolios.append({
            'id': p['id'],
            'nombre': p['nombre'],
            'activos': activos,
            'ventas': ventas,
            'ganancia_cartera': round(ganancia_cartera, 2),
            'ganancia_realizada': round(ganancia_realizada, 2),
            'ganancia_total': round(ganancia_total, 2)
        })

    return render_template(
        'dashboard.html',
        portafolios=portafolios,
        simbolos=sorted(CATALOGO_TICKERS.keys()),
        ganancia_consolidada=round(ganancia_consolidada, 2),
        fuente_precios=fuente_actual()
    )


@app.route('/api/buscar_simbolo')
def buscar_simbolo():
    """Busca símbolos SIMILARES a lo escrito y cotiza su precio en vivo.
    Las similitudes salen del catálogo local (símbolo o nombre de empresa);
    además, si lo escrito es un símbolo exacto aunque no esté en el catálogo,
    se consulta directo a MarketData.app: cualquier símbolo de EE.UU. funciona."""
    q = request.args.get('q', '').upper().strip()
    if not q:
        return jsonify({"status": "error", "message": "Escribe un símbolo para buscar"}), 400

    # 1) Candidatos por similitud (catálogo local, sin gastar peticiones)
    candidatos = []
    for sym, nombre in CATALOGO_TICKERS.items():
        if q in sym or q in nombre.upper():
            candidatos.append(sym)

    # Los que EMPIEZAN con lo escrito van primero; máximo 8 para cuidar tu cuota
    candidatos.sort(key=lambda s: (not s.startswith(q), s))
    candidatos = candidatos[:8]

    # 2) Si lo escrito parece un ticker y no está entre los candidatos,
    #    lo agregamos para consultarlo directo (símbolos fuera del catálogo)
    if parece_simbolo(q) and q not in candidatos:
        candidatos.insert(0, q)

    if not candidatos:
        return jsonify({
            "status": "error",
            "message": f"No hay símbolos similares a '{q}'"
        }), 404

    # 3) Precios en vivo (una sola petición bulk + caché)
    precios = obtener_precios(candidatos)

    resultados = []
    for sym in candidatos:
        if sym in precios:
            resultados.append({
                "simbolo": sym,
                "nombre": CATALOGO_TICKERS.get(sym, "—"),
                "precio": precios[sym]
            })

    if resultados:
        return jsonify({"status": "success", "resultados": resultados, "fuente": fuente_actual()})

    if fuente_actual() == "Sin conexión":
        return jsonify({
            "status": "error",
            "message": "MarketData no responde. Revisa tu token o tu conexión e intenta de nuevo."
        }), 503

    return jsonify({
        "status": "error",
        "message": f"'{q}' no cotiza en MarketData. Verifica el símbolo."
    }), 404


@app.route('/transaccion/guardar', methods=['POST'])
def guardar_transaccion():
    portafolio_id = request.form.get('portafolio_id')
    simbolo = request.form.get('simbolo', '').upper().strip()
    tipo_operacion = request.form.get('tipo_operacion')
    try:
        cantidad = float(request.form.get('cantidad', 0))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "La cantidad debe ser un número."}), 400

    if tipo_operacion not in ('COMPRA', 'VENTA'):
        return jsonify({"status": "error", "message": "Tipo de operación no válido."}), 400

    if cantidad <= 0:
        return jsonify({"status": "error", "message": "La cantidad debe ser un número positivo."}), 400

    if not portafolio_id or not simbolo:
        return jsonify({"status": "error", "message": "Campos no válidos"}), 400

    # COMPRA: el precio SIEMPRE se toma en vivo de MarketData en el servidor.
    # VENTA: el precio lo decide el VENDEDOR (lo escribe en el formulario),
    #        y así el portafolio muestra su ganancia o pérdida al vender.
    if tipo_operacion == 'VENTA':
        try:
            precio_operacion = float(request.form.get('precio_operacion', 0))
        except (TypeError, ValueError):
            return jsonify({"status": "error", "message": "Escribe un precio de venta válido."}), 400
        if precio_operacion <= 0:
            return jsonify({"status": "error", "message": "Escribe el precio al que quieres vender."}), 400
    else:
        precios = obtener_precios([simbolo])
        precio_operacion = precios.get(simbolo)
        if precio_operacion is None:
            return jsonify({
                "status": "error",
                "message": f"No se pudo obtener el precio en vivo de '{simbolo}'. Verifica el símbolo o intenta más tarde."
            }), 503

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Validación: no se puede vender más de lo que se posee
        if tipo_operacion == 'VENTA':
            cur.execute("""
                SELECT COALESCE(SUM(CASE WHEN tipo_operacion = 'COMPRA' THEN cantidad ELSE -cantidad END), 0)
                FROM transacciones
                WHERE portafolio_id = %s AND simbolo = %s;
            """, (portafolio_id, simbolo))
            disponible = float(cur.fetchone()[0])
            if cantidad > disponible:
                cur.close()
                conn.close()
                return jsonify({
                    "status": "error",
                    "message": f"Solo tienes {disponible:g} títulos de {simbolo} en este portafolio."
                }), 400

        cur.execute("""
            INSERT INTO transacciones (portafolio_id, simbolo, tipo_operacion, cantidad, precio_operacion)
            VALUES (%s, %s, %s, %s, %s);
        """, (portafolio_id, simbolo, tipo_operacion, cantidad, precio_operacion))
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({
            "status": "success",
            "message": f"{tipo_operacion} de {cantidad:g} título(s) de {simbolo} al precio de mercado ${precio_operacion:.4f}"
        })
    except Exception as e:
        return jsonify({"status": "error", "message": f"Error de base de datos: {str(e)}"}), 500


@app.route('/portafolio/nuevo', methods=['POST'])
def nuevo_portafolio():
    nombre = request.form.get('nombre', '').strip()
    if not nombre:
        return jsonify({"status": "error", "message": "El nombre del portafolio es obligatorio"}), 400
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        usuario_id = obtener_usuario_publico(cur)
        cur.execute(
            "INSERT INTO portafolios (usuario_id, nombre) VALUES (%s, %s);",
            (usuario_id, nombre)
        )
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({"status": "success", "message": f"Portafolio '{nombre}' creado"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Error de base de datos: {str(e)}"}), 500


@app.route('/portafolio/eliminar', methods=['POST'])
def eliminar_portafolio():
    portafolio_id = request.form.get('portafolio_id')
    if not portafolio_id:
        return jsonify({"status": "error", "message": "Portafolio no válido"}), 400
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        # ON DELETE CASCADE en la tabla transacciones borra también sus movimientos
        cur.execute("DELETE FROM portafolios WHERE id = %s;", (portafolio_id,))
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({"status": "success", "message": "Portafolio eliminado"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Error de base de datos: {str(e)}"}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

