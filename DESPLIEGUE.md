# Cómo publicar la tienda BARON en internet

La carpeta `baron_web` ya está preparada para subirla directo a internet sin cambiar código.

## Opción 1: Render (recomendada, con disco persistente para fotos y base de datos)
1. Subí la carpeta `baron_web` a un repositorio privado o público en GitHub.
2. En **Render.com**, elegí **New → Blueprint** y seleccioná tu repositorio (toma automático el archivo `render.yaml`).
3. El servicio se inicia con `python server.py`, usa el disco `/data` (`DATA_DIR=/data`) para guardar `baron.db` y las fotos nuevas que cargues sin que se pierdan al actualizar.
4. Para dominio propio (ej. `www.baron.com.ar`): en **Settings → Custom Domains** agregá tu dominio y configurá el registro CNAME/A que te indique Render (incluye certificado HTTPS automático).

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
