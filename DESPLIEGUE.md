# Cómo publicar la tienda BARON en internet

La carpeta `baron_web` ya está preparada para subirla directo a internet sin cambiar código.

## Opción 1: Render GRATIS con guardado permanente (sin perder datos de un día para otro)
En el plan **Free** de Render, el servidor se duerme cuando no hay visitas y al despertar reinicia sus archivos locales. Por eso, si no conectás una base externa, al otro día se borran los productos, la contraseña y los datos del negocio.

Para que quede **100% gratis y con guardado permanente para siempre** (productos, fotos nuevas, contraseña y WhatsApp/Instagram):
1. Creá una base PostgreSQL gratuita en **[neon.tech](https://neon.tech)** (plan Free, sin tarjeta) y copiá la **Connection String** (`postgresql://...`).
2. En tu servicio de **Render → Environment → Environment Variables**, agregá estas dos variables:
   - `DATABASE_URL` = *(pegá la Connection String de Neon)*
   - `ADMIN_PASSWORD` = *(tu contraseña secreta para entrar a `/admin`)*
3. Guardá cambios (**Save, rebuild, and deploy**).

> Alternativa paga en Render: usar plan **Starter** con disco `/data` (Blueprint `render.yaml`).

## Opción 2: Railway
1. Subí `baron_web` a GitHub (o usá `railway up` desde la carpeta).
2. Railway detecta automáticamente `Procfile` (`web: python server.py`) y `requirements.txt`.
3. Agregá un **Volume** montado en `/data` y definí la variable de entorno `DATA_DIR=/data` para conservar productos y fotos entre despliegues.
4. En **Settings → Networking → Custom Domain** conectás tu dominio.

## Opción 3: VPS / Docker (Ubuntu, DigitalOcean, DonWeb, Cloud Run, etc.)
```bash
docker build -t baron-tienda .
docker run -d --name baron -p 8080:8080 -e DATA_DIR=/data -v baron_data:/data --restart unless-stopped baron-tienda
```
Luego apuntás Nginx o Caddy como proxy inverso con HTTPS hacia el puerto `8080`.

## Acceso de administrador (solo para el dueño)
- Los clientes que entran a la tienda **no ven** los botones de cargar, editar ni eliminar productos.
- Para entrar a administrar la tienda, abrí **`/admin`** al final de tu link (por ejemplo `https://tu-tienda.onrender.com/admin`) o tocá **`Acceso dueño`** abajo del todo en el pie de página.
- La primera vez te pide crear tu contraseña privada (o podés definir la variable de entorno `ADMIN_PASSWORD` en Render / Railway / Docker).
- Una vez logueado, te aparecen **`+ Cargar producto`**, **`Panel Tienda`** y **`Salir`**.

## Probar en tu PC antes de subir
```bash
pip install -r requirements.txt
python server.py
```
Abrí `http://localhost:8080`.
