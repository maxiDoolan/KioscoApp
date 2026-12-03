from groq import Groq
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI
from pydantic import BaseModel
import requests
import os

app = FastAPI()

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

headers = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json"
}

# --- PRODUCTOS ---

@app.get("/productos")
def get_productos():
    r = requests.get(f"{SUPABASE_URL}/rest/v1/productos?select=*", headers=headers)
    return r.json()

class Producto(BaseModel):
    nombre: str
    categoria: str
    precio: float
    stock: int
    costo: float = 0

@app.post("/productos")
def crear_producto(producto: Producto):
    r = requests.post(
        f"{SUPABASE_URL}/rest/v1/productos",
        headers=headers,
        json=producto.model_dump()
    )
    return {"mensaje": "Producto creado!", "status": r.status_code}

# --- VENTAS ---

class Venta(BaseModel):
    fecha: str
    producto_id: int
    cantidad: int
    total: float
    forma_pago: str

@app.post("/ventas")
def registrar_venta(venta: Venta):
    try:
        # 1. Traer el producto para ver el stock actual
        r = requests.get(
            f"{SUPABASE_URL}/rest/v1/productos?id=eq.{venta.producto_id}&select=*",
            headers=headers
        )
        producto = r.json()[0]
        stock_actual = producto["stock"]

        # 2. Verificar que haya suficiente stock
        if stock_actual < venta.cantidad:
            return {"error": f"Stock insuficiente. Stock actual: {stock_actual}"}

        # 3. Registrar la venta
        requests.post(
            f"{SUPABASE_URL}/rest/v1/ventas",
            headers=headers,
            json=venta.model_dump()
        )

        # 4. Actualizar el stock
        nuevo_stock = stock_actual - venta.cantidad
        requests.patch(
            f"{SUPABASE_URL}/rest/v1/productos?id=eq.{venta.producto_id}",
            headers={**headers, "Prefer": "return=minimal"},
            json={"stock": nuevo_stock}
        )

        return {
            "mensaje": "Venta registrada!",
            "producto": producto["nombre"],
            "stock_anterior": stock_actual,
            "stock_nuevo": nuevo_stock
        }
    except Exception as e:
        return {"error": str(e)}
@app.get("/ventas")
def get_ventas():
    r = requests.get(f"{SUPABASE_URL}/rest/v1/ventas?select=*", headers=headers)
    return r.json()

@app.get("/caja/{fecha}")
def reporte_caja(fecha: str):
    try:
        r = requests.get(
            f"{SUPABASE_URL}/rest/v1/ventas?fecha=eq.{fecha}&select=*",
            headers=headers
        )
        ventas = r.json()

        if not ventas:
            return {"mensaje": "No hay ventas para esa fecha"}

        # Calcular totales por forma de pago
        resumen = {}
        total_general = 0

        for venta in ventas:
            forma = venta["forma_pago"]
            monto = venta["total"]
            resumen[forma] = resumen.get(forma, 0) + monto
            total_general += monto

        return {
            "fecha": fecha,
            "total_general": total_general,
            "por_forma_pago": resumen,
            "cantidad_ventas": len(ventas)
        }
    except Exception as e:
        return {"error": str(e)}

@app.delete("/productos/{id}")
def borrar_producto(id: int):
    try:
        r = requests.delete(
            f"{SUPABASE_URL}/rest/v1/productos?id=eq.{id}",
            headers=headers
        )
        return {"mensaje": f"Producto {id} eliminado!", "status": r.status_code}
    except Exception as e:
        return {"error": str(e)}

class ProductoUpdate(BaseModel):
    precio: float
    stock: int
    costo: float = 0

@app.patch("/productos/{id}")
def actualizar_producto(id: int, datos: ProductoUpdate):
    try:
        r = requests.patch(
            f"{SUPABASE_URL}/rest/v1/productos?id=eq.{id}",
            headers={**headers, "Prefer": "return=minimal"},
            json={"precio": datos.precio, "stock": datos.stock}
        )
        return {"mensaje": "Producto actualizado!", "status": r.status_code}
    except Exception as e:
        return {"error": str(e)}

class Pregunta(BaseModel):
    texto: str

@app.post("/asistente")
def asistente(pregunta: Pregunta):
    try:
        # Traer contexto del kiosco
        r1 = requests.get(f"{SUPABASE_URL}/rest/v1/productos?select=*", headers=headers)
        productos = r1.json()

        r2 = requests.get(f"{SUPABASE_URL}/rest/v1/ventas?select=*", headers=headers)
        ventas = r2.json()

        # Armar contexto
        contexto = "Sos el asistente de un kiosco argentino. Estos son los datos actuales:\n\n"
        contexto += "INVENTARIO:\n"
        for p in productos:
            contexto += f"- {p['nombre']} | precio: ${p['precio']} | costo: ${p.get('costo',0)} | stock: {p['stock']} | categoría: {p['categoria']}\n"

        contexto += f"\nVENTAS RECIENTES (últimas {min(len(ventas),20)}):\n"
        for v in ventas[-20:]:
            contexto += f"- Producto ID {v['producto_id']} | cantidad: {v['cantidad']} | total: ${v['total']} | fecha: {v['fecha']} | pago: {v['forma_pago']}\n"

        respuesta = groq_client.chat.completions.create(
           model="openai/gpt-oss-20b",
            messages=[
                {"role": "system", "content": contexto},
                {"role": "user", "content": pregunta.texto}
            ]
        )

        return {"respuesta": respuesta.choices[0].message.content}

    except Exception as e:
        return {"error": str(e)}