# 🏪 KioscoApp

Sistema de gestión para kioscos de barrio desarrollado con Python.

## 🚀 Tecnologías

- **FastAPI** — API REST backend
- **Streamlit** — Interfaz web frontend
- **Supabase** — Base de datos PostgreSQL
- **Groq AI** — Asistente inteligente

## ✨ Funcionalidades

- 📦 Inventario con control de stock
- ➕ Alta, baja y modificación de productos
- 💰 Precio de costo y ganancia por producto
- 💸 Registro de ventas con descuento automático de stock
- 💳 Caja del día con gráficos y Top 5 productos
- 📅 Comparación hoy vs ayer
- 📋 Historial de ventas por fecha
- 🤖 Asistente IA que analiza ventas y stock

## ▶️ Cómo correr el proyecto

1. Clonar el repositorio
2. Instalar dependencias: `pip install -r requirements.txt`
3. Crear archivo `.env` con las credenciales de Supabase y Groq
4. Correr el backend: `python -m uvicorn main:app --reload`
5. Correr el frontend: `streamlit run frontend/app.py`

## 📁 Estructura

```
KioscoApp/
├── main.py          # API FastAPI
├── frontend/
│   └── app.py       # Interfaz Streamlit
└── .env             # Credenciales (no incluido)
```

## 👤 Autor

Maxi Doolan — [GitHub](https://github.com/maxiDoolan)