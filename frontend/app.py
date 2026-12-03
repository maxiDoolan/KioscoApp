import streamlit as st
import requests
import pandas as pd
from datetime import date, timedelta

API_URL = "https://kioscoapp-production-3f4a6e33.up.railway.app"

st.title("🏪 KioscoApp")

menu = st.sidebar.selectbox("Menú", ["📦 Inventario", "➕ Agregar Producto", "💸 Registrar Venta", "💳 Caja del día", "📋 Historial de ventas", "🤖 Asistente IA"])
if menu == "📦 Inventario":
    st.header("📦 Inventario")

    r = requests.get(f"{API_URL}/productos")
    productos = r.json()

    bajos = [p for p in productos if p["stock"] < 5]
    if bajos:
        st.warning(f"⚠️ {len(bajos)} producto(s) por reponer!")
        for p in bajos:
            st.error(f"🔴 {p['nombre']} — Stock: {p['stock']}")
        st.divider()

    col1, col2 = st.columns(2)
    buscar = col1.text_input("🔍 Buscar")
    categorias = ["todas"] + list(set(p["categoria"] for p in productos))
    categoria_filtro = col2.selectbox("Categoría", categorias)

    filtrados = productos
    if buscar:
        filtrados = [p for p in filtrados if buscar.lower() in p["nombre"].lower()]
    if categoria_filtro != "todas":
        filtrados = [p for p in filtrados if p["categoria"] == categoria_filtro]

    ganancia_total = sum((p["precio"] - p.get("costo", 0)) * p["stock"] for p in filtrados)
    st.metric("💰 Ganancia potencial del inventario", f"${ganancia_total:.0f}")

    st.write(f"**{len(filtrados)} productos**")
    st.divider()

    for p in filtrados:
        color = "🔴" if p["stock"] < 5 else "🟢"
        ganancia_u = p["precio"] - p.get("costo", 0)
        with st.expander(f"{color} {p['nombre']} — ${p['precio']} — Stock: {p['stock']} — {p['categoria']}"):
            if p.get("costo", 0) > 0:
                st.info(f"💰 Ganancia por unidad: ${ganancia_u} | Ganancia total en stock: ${ganancia_u * p['stock']:.0f}")
            st.write("**Agregar stock rápido:**")
            col_a, col_b, col_c = st.columns(3)
            if col_a.button("+5", key=f"plus5_{p['id']}"):
                requests.patch(f"{API_URL}/productos/{p['id']}", json={"precio": p["precio"], "stock": p["stock"] + 5})
                st.rerun()
            if col_b.button("+10", key=f"plus10_{p['id']}"):
                requests.patch(f"{API_URL}/productos/{p['id']}", json={"precio": p["precio"], "stock": p["stock"] + 10})
                st.rerun()
            if col_c.button("+20", key=f"plus20_{p['id']}"):
                requests.patch(f"{API_URL}/productos/{p['id']}", json={"precio": p["precio"], "stock": p["stock"] + 20})
                st.rerun()

            st.divider()

            col1, col2 = st.columns(2)
            nuevo_precio = col1.number_input("Precio", value=float(p["precio"]), key=f"precio_{p['id']}")
            nuevo_stock = col2.number_input("Stock", value=int(p["stock"]), key=f"stock_{p['id']}")

            col3, col4 = st.columns(2)
            if col3.button("💾 Guardar", key=f"save_{p['id']}"):
                requests.patch(f"{API_URL}/productos/{p['id']}", json={"precio": nuevo_precio, "stock": nuevo_stock})
                st.success("Actualizado!")
                st.rerun()
            if col4.button("🗑️ Eliminar", key=f"del_{p['id']}"):
                requests.delete(f"{API_URL}/productos/{p['id']}")
                st.warning("Producto eliminado")
                st.rerun()

elif menu == "➕ Agregar Producto":
    st.header("➕ Agregar Producto")
    nombre = st.text_input("Nombre")
    categoria = st.selectbox("Categoría", ["bebidas", "golosinas", "tabaco", "limpieza", "fiambres", "otros"])
    precio = st.number_input("Precio de venta", min_value=0.0)
    costo = st.number_input("Precio de costo", min_value=0.0)
    stock = st.number_input("Stock inicial", min_value=0)

    if precio > 0 and costo > 0:
        ganancia = precio - costo
        margen = (ganancia / precio) * 100
        st.info(f"💰 Ganancia por unidad: ${ganancia} ({margen:.1f}%)")

    if st.button("Agregar"):
        r = requests.post(f"{API_URL}/productos", json={
            "nombre": nombre,
            "categoria": categoria,
            "precio": precio,
            "stock": stock,
            "costo": costo
        })
        if r.status_code == 200:
            st.success("Producto agregado!")
            st.rerun()
        else:
            st.error("Error al agregar producto")
elif menu == "💸 Registrar Venta":
    st.header("💸 Registrar Venta")
    r = requests.get(f"{API_URL}/productos")
    productos = r.json()
    nombres = [p["nombre"] for p in productos]
    seleccion = st.selectbox("Producto", nombres)
    cantidad = st.number_input("Cantidad", min_value=1, value=1)
    forma_pago = st.selectbox("Forma de pago", ["efectivo", "mercadopago", "debito", "credito"])

    producto = next(p for p in productos if p["nombre"] == seleccion)
    total = producto["precio"] * cantidad
    st.info(f"Total: ${total}")

    if st.button("Registrar"):
        payload = {
            "fecha": str(date.today()),
            "producto_id": producto["id"],
            "cantidad": cantidad,
            "total": total,
            "forma_pago": forma_pago
        }
        res = requests.post(f"{API_URL}/ventas", json=payload)
        resultado = res.json()
        if "error" in resultado:
            st.error(resultado["error"])
        else:
            st.success(f"✅ {resultado['mensaje']} — Stock restante: {resultado['stock_nuevo']}")

elif menu == "💳 Caja del día":
    st.header("💳 Caja del día")
    hoy = str(date.today())
    r = requests.get(f"{API_URL}/caja/{hoy}")
    data = r.json()
    if "total_general" in data:
        st.metric("💰 Total del día", f"${data['total_general']}")
        st.metric("🧾 Ventas realizadas", data["cantidad_ventas"])

        st.subheader("Por forma de pago:")
        col1, col2 = st.columns(2)
        for i, (forma, monto) in enumerate(data["por_forma_pago"].items()):
            if i % 2 == 0:
                col1.metric(forma.capitalize(), f"${monto}")
            else:
                col2.metric(forma.capitalize(), f"${monto}")

        st.divider()

        r2 = requests.get(f"{API_URL}/ventas")
        ventas = r2.json()
        ventas_hoy = [v for v in ventas if v["fecha"] == hoy]

        if ventas_hoy:
            r3 = requests.get(f"{API_URL}/productos")
            productos = {p["id"]: p["nombre"] for p in r3.json()}

            resumen = {}
            for v in ventas_hoy:
                nombre = productos.get(v["producto_id"], "Desconocido")
                resumen[nombre] = resumen.get(nombre, 0) + v["total"]

            st.subheader("📊 Ventas por producto:")
            df = pd.DataFrame(list(resumen.items()), columns=["Producto", "Total"])
            st.bar_chart(df.set_index("Producto"))

            st.divider()

            st.subheader("🏆 Top 5 más vendidos hoy")
            conteo = {}
            for v in ventas_hoy:
                nombre = productos.get(v["producto_id"], "Desconocido")
                conteo[nombre] = conteo.get(nombre, 0) + v["cantidad"]

            top5 = sorted(conteo.items(), key=lambda x: x[1], reverse=True)[:5]

            medallas = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣"]
            for i, (nombre, cantidad) in enumerate(top5):
                st.metric(f"{medallas[i]} {nombre}", f"{cantidad} unidades")
            st.divider()

            # Comparar hoy vs ayer
            st.subheader("📅 Hoy vs Ayer")
            ayer = str(date.today() - timedelta(days=1))
            r4 = requests.get(f"{API_URL}/caja/{ayer}")
            data_ayer = r4.json()

            col1, col2 = st.columns(2)
            total_ayer = data_ayer.get("total_general", 0)
            ventas_ayer = data_ayer.get("cantidad_ventas", 0)
            delta_total = data["total_general"] - total_ayer
            delta_ventas = data["cantidad_ventas"] - ventas_ayer

            col1.metric("💰 Total hoy", f"${data['total_general']}", delta=f"${delta_total:.0f} vs ayer")
            col2.metric("🧾 Ventas hoy", data["cantidad_ventas"], delta=f"{delta_ventas} vs ayer")
    else:
        st.info("No hay ventas hoy")

elif menu == "📋 Historial de ventas":
    st.header("📋 Historial de ventas")

    fecha = st.date_input("Fecha", value=date.today())

    r = requests.get(f"{API_URL}/ventas")
    ventas = r.json()

    ventas_dia = [v for v in ventas if v["fecha"] == str(fecha)]

    if not ventas_dia:
        st.info("No hay ventas para esa fecha")
    else:
        st.write(f"**{len(ventas_dia)} ventas**")

        r2 = requests.get(f"{API_URL}/productos")
        productos = {p["id"]: p["nombre"] for p in r2.json()}

        for v in ventas_dia:
            nombre = productos.get(v["producto_id"], "Producto eliminado")
            st.write(f"🛒 **{nombre}** — x{v['cantidad']} — ${v['total']} — {v['forma_pago']}")

        st.divider()
        st.metric("Total del día", f"${sum(v['total'] for v in ventas_dia)}")


elif menu == "🤖 Asistente IA":
    st.header("🤖 Asistente IA")
    st.write("Preguntame sobre tu kiosco: ventas, stock, ganancias...")

    pregunta = st.text_input("¿Qué querés saber?", placeholder="¿Qué producto me conviene reponer?")

    if st.button("Preguntar") and pregunta:
        with st.spinner("Pensando..."):
            r = requests.post(f"{API_URL}/asistente", json={"texto": pregunta})
            resultado = r.json()
            if "respuesta" in resultado:
                st.success(resultado["respuesta"])
            else:
                st.error(resultado.get("error", "Error desconocido"))

