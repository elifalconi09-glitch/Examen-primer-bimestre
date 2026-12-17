import os, io, csv
from flask import Flask, render_template, request, jsonify, send_file
import mysql.connector
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)

def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "capacitacion"),
    )

def build_filters(args):
    where = ["1=1"]; params = []
    anio = args.get("anio"); mes = args.get("mes")
    ciudad = args.get("ciudad"); categoria = args.get("categoria")
    if anio:      where.append("YEAR(i.fecha) = %s"); params.append(int(anio))
    if mes:       where.append("MONTH(i.fecha) = %s"); params.append(int(mes))
    if ciudad:    where.append("s.ciudad = %s"); params.append(ciudad)
    if categoria: where.append("cat.nombre = %s"); params.append(categoria)
    return " AND ".join(where), params

BASE_FROM = """
FROM inscripciones i
JOIN cursos c        ON c.id = i.id_item
JOIN categorias cat  ON cat.id = c.id_categoria
JOIN sedes s         ON s.id = i.id_sede
JOIN participantes p ON p.id = i.id_persona
"""

@app.route("/")
def index(): return render_template("index.html")

@app.route("/api/kpis")
def api_kpis():
    where, params = build_filters(request.args)
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute(f"""
        SELECT
          SUM(CASE WHEN i.estado='Completada' THEN 1 ELSE 0 END) AS completadas,
          COALESCE(SUM(CASE WHEN i.estado='Completada' THEN i.horas * i.precio_unitario ELSE 0 END), 0) AS ingresos,
          COALESCE(SUM(CASE WHEN i.estado='Completada' THEN i.horas * i.costo_unitario ELSE 0 END), 0) AS costos,
          COUNT(*) AS total,
          SUM(CASE WHEN i.estado='Cancelada' THEN 1 ELSE 0 END) AS canceladas
        {BASE_FROM} WHERE {where}
    """, params)
    r = cur.fetchone(); cur.close(); conn.close()
    ing = float(r["ingresos"]); cos = float(r["costos"])
    tot = r["total"] or 1; can = r["canceladas"] or 0
    return jsonify({
        "completadas": int(r["completadas"] or 0),
        "ingresos": round(ing, 2),
        "margen": round(ing - cos, 2),
        "pct_cancelaciones": round(100 * can / tot, 2),
    })

@app.route("/api/tendencia")
def api_tendencia():
    where, params = build_filters(request.args)
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute(f"""
        SELECT DATE_FORMAT(i.fecha, '%Y-%m') AS mes,
               COALESCE(SUM(i.horas * i.precio_unitario), 0) AS ingresos
        {BASE_FROM} WHERE {where} AND i.estado='Completada'
        GROUP BY mes ORDER BY mes
    """, params)
    rows = cur.fetchall(); cur.close(); conn.close()
    return jsonify({"labels": [r["mes"] for r in rows], "values": [float(r["ingresos"]) for r in rows]})

@app.route("/api/sedes")
def api_sedes():
    where, params = build_filters(request.args)
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute(f"""
        SELECT s.ciudad AS sede, COALESCE(SUM(i.horas * i.precio_unitario), 0) AS ingresos
        {BASE_FROM} WHERE {where} AND i.estado='Completada'
        GROUP BY s.ciudad ORDER BY ingresos DESC
    """, params)
    rows = cur.fetchall(); cur.close(); conn.close()
    return jsonify({"labels": [r["sede"] for r in rows], "values": [float(r["ingresos"]) for r in rows]})

@app.route("/api/top5")
def api_top5():
    where, params = build_filters(request.args)
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute(f"""
        SELECT c.nombre AS curso, COUNT(*) AS solicitudes
        {BASE_FROM} WHERE {where}
        GROUP BY c.nombre ORDER BY solicitudes DESC LIMIT 5
    """, params)
    rows = cur.fetchall(); cur.close(); conn.close()
    return jsonify({"labels": [r["curso"] for r in rows], "values": [int(r["solicitudes"]) for r in rows]})

@app.route("/api/horas_trimestre")
def api_horas_trimestre():
    where, params = build_filters(request.args)
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute(f"""
        SELECT CONCAT(YEAR(i.fecha), '-T', QUARTER(i.fecha)) AS trimestre,
               cat.nombre AS area, SUM(i.horas) AS horas
        {BASE_FROM} WHERE {where} AND i.estado='Completada'
        GROUP BY trimestre, cat.nombre ORDER BY trimestre, horas DESC
    """, params)
    rows = cur.fetchall(); cur.close(); conn.close()
    return jsonify(rows)

@app.route("/api/filtros_opciones")
def api_opciones():
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute("SELECT DISTINCT YEAR(fecha) AS anio FROM inscripciones ORDER BY anio")
    anios = [r["anio"] for r in cur.fetchall()]
    cur.execute("SELECT DISTINCT ciudad FROM sedes ORDER BY ciudad")
    ciudades = [r["ciudad"] for r in cur.fetchall()]
    cur.execute("SELECT nombre FROM categorias ORDER BY nombre")
    cats = [r["nombre"] for r in cur.fetchall()]
    cur.close(); conn.close()
    return jsonify({"anios": anios, "ciudades": ciudades, "categorias": cats})

@app.route("/api/registros")
def api_registros():
    where, params = build_filters(request.args)
    q = request.args.get("q", "").strip()
    page = max(int(request.args.get("page", 1)), 1)
    limit = int(request.args.get("limit", 10))
    offset = (page - 1) * limit
    extra = []
    if q:
        extra.append("(c.nombre LIKE %s OR p.codigo LIKE %s OR s.ciudad LIKE %s OR cat.nombre LIKE %s)")
        like = f"%{q}%"; params.extend([like, like, like, like])
    extra_sql = (" AND " + " AND ".join(extra)) if extra else ""
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute(f"SELECT COUNT(*) AS total {BASE_FROM} WHERE {where}{extra_sql}", params)
    total = cur.fetchone()["total"]
    cur.execute(f"""
        SELECT i.id, i.fecha, p.codigo AS participante, c.nombre AS curso,
               cat.nombre AS categoria, s.ciudad, i.horas, i.estado,
               ROUND(i.horas * i.precio_unitario, 2) AS importe
        {BASE_FROM} WHERE {where}{extra_sql}
        ORDER BY i.fecha DESC, i.id DESC LIMIT %s OFFSET %s
    """, params + [limit, offset])
    rows = cur.fetchall()
    for r in rows:
        if r["fecha"]: r["fecha"] = r["fecha"].strftime("%Y-%m-%d")
    cur.close(); conn.close()
    return jsonify({"rows": rows, "total": total, "page": page, "pages": (total + limit - 1) // limit if total else 0})

@app.route("/api/export/csv")
def export_csv():
    where, params = build_filters(request.args)
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute(f"""
        SELECT i.id, i.fecha, p.codigo AS participante, c.nombre AS curso,
               cat.nombre AS categoria, s.ciudad, i.horas, i.estado,
               ROUND(i.horas * i.precio_unitario, 2) AS importe
        {BASE_FROM} WHERE {where} ORDER BY i.fecha DESC
    """, params)
    rows = cur.fetchall(); cur.close(); conn.close()
    output = io.StringIO()
    w = csv.writer(output, delimiter=";")
    w.writerow(["ID","Fecha","Participante","Curso","Categoría","Ciudad","Horas","Estado","Importe"])
    for r in rows:
        w.writerow([r["id"], r["fecha"].strftime("%Y-%m-%d") if r["fecha"] else "",
                    r["participante"], r["curso"], r["categoria"], r["ciudad"],
                    r["horas"], r["estado"], r["importe"]])
    return send_file(io.BytesIO(output.getvalue().encode("utf-8-sig")),
                     mimetype="text/csv; charset=utf-8",
                     as_attachment=True, download_name="inscripciones.csv")

if __name__ == "__main__":
    app.run(debug=True)
