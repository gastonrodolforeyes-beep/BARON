from pathlib import Path
from datetime import datetime, timezone
import io, json, sqlite3, uuid
from aiohttp import web
from PIL import Image, ImageOps

BASE = Path(__file__).resolve().parent
STATIC = BASE / 'static'
MEDIA = BASE / 'media'
UPLOADS = MEDIA / 'uploads'
SEED = MEDIA / 'seed'
DB_PATH = BASE / 'baron.db'
FONTS_DIR = BASE / 'fonts'
VIDEOS_DIR = BASE / 'videos'

UPLOADS.mkdir(parents=True, exist_ok=True)

CATEGORIES = [
    {'slug': 'remeras', 'name': 'Remeras', 'short': 'Remeras'},
    {'slug': 'pantalones', 'name': 'Pantalones', 'short': 'Pantalones'},
    {'slug': 'bermudas', 'name': 'Bermudas', 'short': 'Bermudas'},
    {'slug': 'short-de-bano', 'name': 'Short de baño', 'short': 'Short de baño'},
    {'slug': 'camisas', 'name': 'Camisas', 'short': 'Camisas'},
    {'slug': 'ropa-interior', 'name': 'Ropa interior', 'short': 'Ropa interior'},
    {'slug': 'accesorios', 'name': 'Accesorios', 'short': 'Accesorios'},
    {'slug': 'gorras', 'name': 'Gorras', 'short': 'Gorras'},
    {'slug': 'promos', 'name': 'Promos', 'short': 'Promos'},
]
VALID_CATS = {c['slug'] for c in CATEGORIES}


def db_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = db_conn()
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price INTEGER,
            compare_price INTEGER,
            badge TEXT DEFAULT '',
            description TEXT DEFAULT '',
            sizes TEXT DEFAULT '',
            colors TEXT DEFAULT '',
            stock_status TEXT DEFAULT 'disponible',
            featured INTEGER DEFAULT 0,
            image_url TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS store_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            store_name TEXT NOT NULL DEFAULT 'BARON',
            tagline TEXT NOT NULL DEFAULT 'TU ESTILO, A OTRA ALTURA.',
            whatsapp TEXT DEFAULT '',
            instagram TEXT DEFAULT '',
            address TEXT DEFAULT '',
            hours TEXT DEFAULT ''
        )
    ''')
    cur.execute('SELECT COUNT(*) FROM store_settings')
    if cur.fetchone()[0] == 0:
        cur.execute(
            'INSERT INTO store_settings (id, store_name, tagline, whatsapp, instagram, address, hours) VALUES (1, ?, ?, ?, ?, ?, ?)',
            ('BARON', 'TU ESTILO, A OTRA ALTURA.', '', '', '', '')
        )

    cur.execute('SELECT COUNT(*) FROM products')
    if cur.fetchone()[0] == 0:
        now = datetime.now(timezone.utc).isoformat()
        seed_items = [
            ('Promo 2 Remeras', 'promos', 30000, None, 'PROMO',
             'Combo promocional de 2 remeras lisas (blanca y negra). Consultá talles disponibles.',
             'S, M, L, XL', 'Negro, Blanco', 'disponible', 1, '/media/seed/promo_remeras.png'),
            ('Gorra LA Negro & Blanco', 'gorras', None, None, 'NUEVO',
             'Par de gorras LA bordadas en negro y beige claro con visera curva.',
             'Único', 'Negro, Blanco', 'disponible', 1, '/media/seed/01_la_negro_blanco.jpg'),
            ('Gorras Escudo Amarillo/Azul & Bordó', 'gorras', None, None, '',
             'Gorras deportivas con escudo bordado y franjas en visera.',
             'Único', 'Amarillo/Azul, Bordó', 'disponible', 1, '/media/seed/02_boca_river.jpg'),
            ('Gorra LA Beige & Verde Oliva', 'gorras', None, None, 'NUEVO',
             'Gorras clásicas LA en tonos neutros con bordado frontal.',
             'Único', 'Beige, Verde Oliva', 'disponible', 0, '/media/seed/03_la_beige_verde.jpg'),
            ('Gorra Argentina Mapa Celeste & Arena', 'gorras', None, None, '',
             'Gorras con bordado de Islas Malvinas con bandera argentina.',
             'Único', 'Celeste, Arena', 'disponible', 1, '/media/seed/04_mapa_celeste_beige.jpg'),
            ('Gorra Vans Gris & Celeste', 'gorras', None, None, '',
             'Gorras urbanas con parche frontal bordado.',
             'Único', 'Gris, Celeste', 'disponible', 0, '/media/seed/05_vans_gris_celeste.jpg'),
            ('Gorra Campeones 1978·1986·2022 Par', 'gorras', None, None, '',
             'Gorras bordadas en hilo dorado con las 3 estrellas.',
             'Único', 'Beige, Verde Oliva', 'disponible', 0, '/media/seed/06_argentina_beige_negro.jpg'),
            ('Gorra Campeones Verde Oliva', 'gorras', None, None, 'DESTACADO',
             'Gorra verde oliva gastado con bordado dorado frontal.',
             'Único', 'Verde Oliva', 'disponible', 0, '/media/seed/07_argentina_verde.jpg'),
            ('Gorra LA Visera Plana Azul & Negro', 'gorras', None, None, 'NUEVO',
             'Gorras 9FIFTY ajustables con logo LA en relieve.',
             'Único', 'Azul, Negro', 'disponible', 1, '/media/seed/08_la_azul_negro.jpg'),
            ('Gorra LA Visera Plana Negro Detalle', 'gorras', None, None, 'DESTACADO',
             'Gorra negra 9FIFTY ajustable con bordado LA celeste.',
             'Único', 'Negro', 'disponible', 1, '/media/seed/09_la_negro_detalle.jpg'),
            ('Gorras LA & NY Negro', 'gorras', None, None, '',
             'Par de gorras 9FIFTY negras con bordados LA y NY en celeste.',
             'Único', 'Negro', 'disponible', 0, '/media/seed/10_la_ny_negro.jpg'),
            ('Gorras CABJ Azul & Celeste', 'gorras', None, None, '',
             'Gorras gastadas en tonos azul y celeste con escudo CABJ bordado.',
             'Único', 'Azul, Celeste', 'disponible', 0, '/media/seed/11_boca_azul.jpg'),
            ('Gorra CABJ Full Black', 'gorras', None, None, 'DESTACADO',
             'Gorra negra tono sobre tono con escudo CABJ y tres tiras en visera.',
             'Único', 'Negro', 'disponible', 1, '/media/seed/12_boca_negro.jpg'),
        ]
        cur.executemany(
            '''INSERT INTO products
               (name, category, price, compare_price, badge, description, sizes, colors, stock_status, featured, image_url, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            [(*item, now) for item in seed_items]
        )
    conn.commit()
    conn.close()


def row_to_dict(row):
    return dict(row)


def save_uploaded_image(raw_bytes, filename=''):
    im = Image.open(io.BytesIO(raw_bytes))
    im = ImageOps.exif_transpose(im)
    if im.mode in ('RGBA', 'LA', 'P'):
        # Keep transparency as PNG if image actually has non-opaque alpha
        rgba = im.convert('RGBA')
        alpha_min = rgba.getchannel('A').getextrema()[0]
        if alpha_min < 250:
            rgba.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
            name = f'{uuid.uuid4().hex[:12]}.png'
            rgba.save(UPLOADS / name, optimize=True)
            return f'/media/uploads/{name}'
        im = rgba.convert('RGB')
    else:
        im = im.convert('RGB')
    im.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
    name = f'{uuid.uuid4().hex[:12]}.jpg'
    im.save(UPLOADS / name, quality=92, optimize=True)
    return f'/media/uploads/{name}'


def parse_opt_int(val):
    if val is None:
        return None
    s = str(val).strip().replace('.', '').replace(',', '').replace('$', '')
    if not s:
        return None
    try:
        n = int(s)
        return n if n >= 0 else None
    except ValueError:
        return None


async def api_bootstrap(request):
    conn = db_conn()
    products = [row_to_dict(r) for r in conn.execute('SELECT * FROM products ORDER BY featured DESC, id DESC').fetchall()]
    settings = row_to_dict(conn.execute('SELECT * FROM store_settings WHERE id = 1').fetchone())
    conn.close()
    return web.json_response({'categories': CATEGORIES, 'products': products, 'settings': settings})


async def api_list_products(request):
    cat = request.query.get('category', '').strip()
    q = request.query.get('q', '').strip().lower()
    conn = db_conn()
    rows = conn.execute('SELECT * FROM products ORDER BY featured DESC, id DESC').fetchall()
    conn.close()
    items = [row_to_dict(r) for r in rows]
    if cat and cat != 'all':
        items = [x for x in items if x['category'] == cat]
    if q:
        items = [x for x in items if q in x['name'].lower() or q in x['description'].lower() or q in x['colors'].lower()]
    return web.json_response({'products': items})


async def parse_product_payload(request):
    ctype = request.content_type or ''
    fields = {}
    image_bytes = None
    image_name = ''
    if 'multipart/form-data' in ctype:
        reader = await request.multipart()
        async for part in reader:
            if part.name == 'image':
                data = await part.read(decode=False)
                if data:
                    image_bytes = data
                    image_name = part.filename or ''
            else:
                fields[part.name] = (await part.text()).strip()
    else:
        fields = await request.json()
    return fields, image_bytes, image_name


async def api_create_product(request):
    try:
        fields, image_bytes, image_name = await parse_product_payload(request)
    except Exception as e:
        return web.json_response({'error': f'Datos inválidos: {e}'}, status=400)

    name = str(fields.get('name', '')).strip()
    category = str(fields.get('category', '')).strip()
    if not name:
        return web.json_response({'error': 'El nombre del producto es obligatorio.'}, status=400)
    if category not in VALID_CATS:
        return web.json_response({'error': 'Rubro inválido.'}, status=400)

    image_url = str(fields.get('image_url', '')).strip()
    if image_bytes:
        try:
            image_url = save_uploaded_image(image_bytes, image_name)
        except Exception:
            return web.json_response({'error': 'No se pudo procesar la imagen subida.'}, status=400)
    if not image_url:
        return web.json_response({'error': 'Subí una foto del producto.'}, status=400)

    price = parse_opt_int(fields.get('price'))
    compare_price = parse_opt_int(fields.get('compare_price'))
    badge = str(fields.get('badge', '')).strip()[:24]
    description = str(fields.get('description', '')).strip()[:500]
    sizes = str(fields.get('sizes', '')).strip()[:120]
    colors = str(fields.get('colors', '')).strip()[:120]
    stock_status = str(fields.get('stock_status', 'disponible')).strip()
    if stock_status not in ('disponible', 'ultimas_unidades', 'sin_stock'):
        stock_status = 'disponible'
    featured = 1 if str(fields.get('featured', '0')).lower() in ('1', 'true', 'yes', 'on') else 0
    now = datetime.now(timezone.utc).isoformat()

    conn = db_conn()
    cur = conn.cursor()
    cur.execute(
        '''INSERT INTO products
           (name, category, price, compare_price, badge, description, sizes, colors, stock_status, featured, image_url, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (name, category, price, compare_price, badge, description, sizes, colors, stock_status, featured, image_url, now)
    )
    pid = cur.lastrowid
    conn.commit()
    row = row_to_dict(conn.execute('SELECT * FROM products WHERE id = ?', (pid,)).fetchone())
    conn.close()
    return web.json_response({'product': row}, status=201)


async def api_update_product(request):
    pid = int(request.match_info['id'])
    conn = db_conn()
    existing = conn.execute('SELECT * FROM products WHERE id = ?', (pid,)).fetchone()
    if not existing:
        conn.close()
        return web.json_response({'error': 'Producto no encontrado.'}, status=404)
    existing = row_to_dict(existing)

    try:
        fields, image_bytes, image_name = await parse_product_payload(request)
    except Exception as e:
        conn.close()
        return web.json_response({'error': f'Datos inválidos: {e}'}, status=400)

    name = str(fields.get('name', existing['name'])).strip() or existing['name']
    category = str(fields.get('category', existing['category'])).strip()
    if category not in VALID_CATS:
        category = existing['category']

    image_url = existing['image_url']
    if image_bytes:
        try:
            image_url = save_uploaded_image(image_bytes, image_name)
        except Exception:
            conn.close()
            return web.json_response({'error': 'No se pudo procesar la nueva imagen.'}, status=400)
    elif fields.get('image_url'):
        image_url = str(fields['image_url']).strip()

    price = parse_opt_int(fields['price']) if 'price' in fields else existing['price']
    compare_price = parse_opt_int(fields['compare_price']) if 'compare_price' in fields else existing['compare_price']
    badge = str(fields.get('badge', existing['badge'])).strip()[:24]
    description = str(fields.get('description', existing['description'])).strip()[:500]
    sizes = str(fields.get('sizes', existing['sizes'])).strip()[:120]
    colors = str(fields.get('colors', existing['colors'])).strip()[:120]
    stock_status = str(fields.get('stock_status', existing['stock_status'])).strip()
    if stock_status not in ('disponible', 'ultimas_unidades', 'sin_stock'):
        stock_status = existing['stock_status']
    featured = existing['featured']
    if 'featured' in fields:
        featured = 1 if str(fields['featured']).lower() in ('1', 'true', 'yes', 'on') else 0

    conn.execute(
        '''UPDATE products
           SET name=?, category=?, price=?, compare_price=?, badge=?, description=?, sizes=?, colors=?, stock_status=?, featured=?, image_url=?
           WHERE id=?''',
        (name, category, price, compare_price, badge, description, sizes, colors, stock_status, featured, image_url, pid)
    )
    conn.commit()
    row = row_to_dict(conn.execute('SELECT * FROM products WHERE id = ?', (pid,)).fetchone())
    conn.close()
    return web.json_response({'product': row})


async def api_delete_product(request):
    pid = int(request.match_info['id'])
    conn = db_conn()
    existing = conn.execute('SELECT * FROM products WHERE id = ?', (pid,)).fetchone()
    if not existing:
        conn.close()
        return web.json_response({'error': 'Producto no encontrado.'}, status=404)
    img_url = existing['image_url']
    conn.execute('DELETE FROM products WHERE id = ?', (pid,))
    conn.commit()
    conn.close()

    if img_url.startswith('/media/uploads/'):
        p = UPLOADS / Path(img_url).name
        if p.exists():
            try: p.unlink()
            except OSError: pass
    return web.json_response({'deleted': pid})


async def api_update_settings(request):
    data = await request.json()
    store_name = str(data.get('store_name', 'BARON')).strip()[:40] or 'BARON'
    tagline = str(data.get('tagline', 'TU ESTILO, A OTRA ALTURA.')).strip()[:100] or 'TU ESTILO, A OTRA ALTURA.'
    whatsapp = str(data.get('whatsapp', '')).strip()[:40]
    instagram = str(data.get('instagram', '')).strip()[:60]
    address = str(data.get('address', '')).strip()[:120]
    hours = str(data.get('hours', '')).strip()[:80]
    conn = db_conn()
    conn.execute(
        'UPDATE store_settings SET store_name=?, tagline=?, whatsapp=?, instagram=?, address=?, hours=? WHERE id=1',
        (store_name, tagline, whatsapp, instagram, address, hours)
    )
    conn.commit()
    settings = row_to_dict(conn.execute('SELECT * FROM store_settings WHERE id = 1').fetchone())
    conn.close()
    return web.json_response({'settings': settings})


async def index(request):
    return web.FileResponse(STATIC / 'index.html')


async def serve_video(request):
    name = request.match_info['name']
    if name not in ('promo_baron_gorras.mp4', 'promo_baron.mp4'):
        raise web.HTTPNotFound()
    p = VIDEOS_DIR / name
    if not p.exists():
        raise web.HTTPNotFound()
    return web.FileResponse(p)


@web.middleware
async def preview_headers(request, handler):
    resp = await handler(request)
    # Allow iframe embedding and disable aggressive caching on API responses
    if request.path.startswith('/api/'):
        resp.headers['Cache-Control'] = 'no-store'
    return resp


def create_app():
    init_db()
    app = web.Application(client_max_size=25 * 1024 * 1024, middlewares=[preview_headers])
    app.router.add_get('/', index)
    app.router.add_get('/api/bootstrap', api_bootstrap)
    app.router.add_get('/api/products', api_list_products)
    app.router.add_post('/api/products', api_create_product)
    app.router.add_put(r'/api/products/{id:\d+}', api_update_product)
    app.router.add_delete(r'/api/products/{id:\d+}', api_delete_product)
    app.router.add_put('/api/settings', api_update_settings)
    app.router.add_get('/videos/{name}', serve_video)
    app.router.add_static('/static/', STATIC, show_index=False)
    app.router.add_static('/media/', MEDIA, show_index=False)
    if FONTS_DIR.exists():
        app.router.add_static('/fonts/', FONTS_DIR, show_index=False)
    return app


if __name__ == '__main__':
    web.run_app(create_app(), host='0.0.0.0', port=8080, print=lambda s: print(s, flush=True))
