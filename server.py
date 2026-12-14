from pathlib import Path
from datetime import datetime, timezone
import hashlib, hmac, io, json, os, secrets, sqlite3, time, uuid
from aiohttp import web
from PIL import Image, ImageOps

BASE = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get('DATA_DIR', str(BASE))).resolve()
STATIC = BASE / 'static'
MEDIA = BASE / 'media'
UPLOADS = DATA_DIR / 'uploads' if DATA_DIR != BASE else MEDIA / 'uploads'
SEED = MEDIA / 'seed'
DB_PATH = DATA_DIR / 'baron.db'
FONTS_DIR = BASE / 'fonts'
VIDEOS_DIR = BASE / 'videos'

DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS.mkdir(parents=True, exist_ok=True)

COOKIE_NAME = 'baron_admin'
COOKIE_TTL = 14 * 24 * 3600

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
PUBLIC_SETTINGS_COLS = ('store_name', 'tagline', 'whatsapp', 'instagram', 'address', 'hours')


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
            hours TEXT DEFAULT '',
            admin_password_hash TEXT DEFAULT '',
            session_secret TEXT DEFAULT ''
        )
    ''')
    # Migrate existing baron.db if columns are missing
    cols = {r[1] for r in cur.execute('PRAGMA table_info(store_settings)').fetchall()}
    if 'admin_password_hash' not in cols:
        cur.execute("ALTER TABLE store_settings ADD COLUMN admin_password_hash TEXT DEFAULT ''")
    if 'session_secret' not in cols:
        cur.execute("ALTER TABLE store_settings ADD COLUMN session_secret TEXT DEFAULT ''")

    cur.execute('SELECT COUNT(*) FROM store_settings')
    if cur.fetchone()[0] == 0:
        cur.execute(
            'INSERT INTO store_settings (id, store_name, tagline, whatsapp, instagram, address, hours, admin_password_hash, session_secret) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?)',
            ('BARON', 'TU ESTILO, A OTRA ALTURA.', '', '', '', '', '', secrets.token_hex(32))
        )
    else:
        sec_row = cur.execute('SELECT session_secret FROM store_settings WHERE id = 1').fetchone()
        if not sec_row or not sec_row[0]:
            cur.execute('UPDATE store_settings SET session_secret = ? WHERE id = 1', (secrets.token_hex(32),))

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


def public_settings(row):
    d = dict(row)
    return {k: d.get(k, '') for k in PUBLIC_SETTINGS_COLS}


# --- Auth helpers ---
def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 200_000).hex()
    return f'{salt}${dk}'


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, dk = stored.split('$', 1)
    except ValueError:
        return False
    check = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 200_000).hex()
    return hmac.compare_digest(check, dk)


def get_auth_context():
    env_pw = os.environ.get('ADMIN_PASSWORD', '').strip()
    conn = db_conn()
    row = conn.execute('SELECT admin_password_hash, session_secret FROM store_settings WHERE id = 1').fetchone()
    conn.close()
    stored_hash = (row['admin_password_hash'] or '') if row else ''
    db_secret = (row['session_secret'] or '') if row else ''
    secret = os.environ.get('SESSION_SECRET', '').strip() or db_secret or 'baron-fallback-secret'
    env_managed = bool(env_pw)
    needs_setup = (not env_managed) and (not stored_hash)
    fp_source = env_pw if env_managed else stored_hash
    fp = hashlib.sha256(fp_source.encode('utf-8')).hexdigest()[:12] if fp_source else 'none'
    return {
        'env_pw': env_pw,
        'stored_hash': stored_hash,
        'secret': secret,
        'env_managed': env_managed,
        'needs_setup': needs_setup,
        'fp': fp,
    }


def make_session_token(ctx) -> str:
    exp = int(time.time()) + COOKIE_TTL
    msg = f'{exp}.{ctx["fp"]}'.encode('utf-8')
    sig = hmac.new(ctx['secret'].encode('utf-8'), msg, hashlib.sha256).hexdigest()
    return f'{exp}.{sig}'


def is_admin(request) -> bool:
    token = request.cookies.get(COOKIE_NAME, '')
    if not token or '.' not in token:
        return False
    ctx = get_auth_context()
    if ctx['needs_setup']:
        return False
    try:
        exp_str, sig = token.split('.', 1)
        exp = int(exp_str)
    except ValueError:
        return False
    if exp < int(time.time()):
        return False
    msg = f'{exp}.{ctx["fp"]}'.encode('utf-8')
    expected = hmac.new(ctx['secret'].encode('utf-8'), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected)


def auth_status_dict(request):
    ctx = get_auth_context()
    return {
        'authenticated': is_admin(request),
        'needs_setup': ctx['needs_setup'],
        'env_managed': ctx['env_managed'],
    }


def save_uploaded_image(raw_bytes, filename=''):
    im = Image.open(io.BytesIO(raw_bytes))
    im = ImageOps.exif_transpose(im)
    if im.mode in ('RGBA', 'LA', 'P'):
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


# --- Auth endpoints ---
async def api_auth_status(request):
    return web.json_response(auth_status_dict(request))


async def api_auth_login(request):
    try:
        data = await request.json()
    except Exception:
        return web.json_response({'error': 'Solicitud inválida.'}, status=400)
    password = str(data.get('password', '')).strip()
    ctx = get_auth_context()

    if ctx['needs_setup']:
        if len(password) < 4:
            return web.json_response({'error': 'Elegí una contraseña de al menos 4 caracteres.'}, status=400)
        new_hash = hash_password(password)
        conn = db_conn()
        conn.execute('UPDATE store_settings SET admin_password_hash = ? WHERE id = 1', (new_hash,))
        conn.commit()
        conn.close()
        ctx = get_auth_context()
    else:
        if ctx['env_managed']:
            ok = hmac.compare_digest(password, ctx['env_pw'])
        else:
            ok = verify_password(password, ctx['stored_hash'])
        if not ok:
            return web.json_response({'error': 'Contraseña incorrecta.'}, status=401)

    token = make_session_token(ctx)
    resp = web.json_response({'ok': True, 'authenticated': True, 'needs_setup': False, 'env_managed': ctx['env_managed']})
    resp.set_cookie(COOKIE_NAME, token, max_age=COOKIE_TTL, httponly=True, samesite='Lax', path='/')
    return resp


async def api_auth_logout(request):
    resp = web.json_response({'ok': True, 'authenticated': False})
    resp.del_cookie(COOKIE_NAME, path='/')
    return resp


async def api_auth_change_password(request):
    if not is_admin(request):
        return web.json_response({'error': 'Acceso solo para administrador.'}, status=401)
    ctx = get_auth_context()
    if ctx['env_managed']:
        return web.json_response({'error': 'La contraseña se controla desde la variable ADMIN_PASSWORD del servidor.'}, status=400)
    try:
        data = await request.json()
    except Exception:
        return web.json_response({'error': 'Solicitud inválida.'}, status=400)
    current_pw = str(data.get('current_password', '')).strip()
    new_pw = str(data.get('new_password', '')).strip()
    if not verify_password(current_pw, ctx['stored_hash']):
        return web.json_response({'error': 'La contraseña actual no coincide.'}, status=401)
    if len(new_pw) < 4:
        return web.json_response({'error': 'La nueva contraseña debe tener al menos 4 caracteres.'}, status=400)
    new_hash = hash_password(new_pw)
    conn = db_conn()
    conn.execute('UPDATE store_settings SET admin_password_hash = ? WHERE id = 1', (new_hash,))
    conn.commit()
    conn.close()
    new_ctx = get_auth_context()
    token = make_session_token(new_ctx)
    resp = web.json_response({'ok': True})
    resp.set_cookie(COOKIE_NAME, token, max_age=COOKIE_TTL, httponly=True, samesite='Lax', path='/')
    return resp


# --- Store endpoints ---
async def api_bootstrap(request):
    conn = db_conn()
    products = [row_to_dict(r) for r in conn.execute('SELECT * FROM products ORDER BY featured DESC, id DESC').fetchall()]
    settings = public_settings(conn.execute('SELECT * FROM store_settings WHERE id = 1').fetchone())
    conn.close()
    return web.json_response({
        'categories': CATEGORIES,
        'products': products,
        'settings': settings,
        'auth': auth_status_dict(request),
    })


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
    if not is_admin(request):
        return web.json_response({'error': 'Acceso solo para administrador.'}, status=401)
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
    if not is_admin(request):
        return web.json_response({'error': 'Acceso solo para administrador.'}, status=401)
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
    if not is_admin(request):
        return web.json_response({'error': 'Acceso solo para administrador.'}, status=401)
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
    if not is_admin(request):
        return web.json_response({'error': 'Acceso solo para administrador.'}, status=401)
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
    settings = public_settings(conn.execute('SELECT * FROM store_settings WHERE id = 1').fetchone())
    conn.close()
    return web.json_response({'settings': settings})


async def index(request):
    return web.FileResponse(STATIC / 'index.html')


async def health(request):
    return web.json_response({'status': 'ok'})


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
    if request.path.startswith('/api/') or request.path.startswith('/static/') or request.path in ('/', '/admin'):
        resp.headers['Cache-Control'] = 'no-store'
    return resp


def create_app():
    init_db()
    app = web.Application(client_max_size=25 * 1024 * 1024, middlewares=[preview_headers])
    app.router.add_get('/', index)
    app.router.add_get('/admin', index)
    app.router.add_get('/health', health)
    app.router.add_get('/api/auth/status', api_auth_status)
    app.router.add_post('/api/auth/login', api_auth_login)
    app.router.add_post('/api/auth/logout', api_auth_logout)
    app.router.add_post('/api/auth/change-password', api_auth_change_password)
    app.router.add_get('/api/bootstrap', api_bootstrap)
    app.router.add_get('/api/products', api_list_products)
    app.router.add_post('/api/products', api_create_product)
    app.router.add_put(r'/api/products/{id:\d+}', api_update_product)
    app.router.add_delete(r'/api/products/{id:\d+}', api_delete_product)
    app.router.add_put('/api/settings', api_update_settings)
    app.router.add_get('/videos/{name}', serve_video)
    app.router.add_static('/static/', STATIC, show_index=False)
    app.router.add_static('/media/uploads/', UPLOADS, show_index=False)
    app.router.add_static('/media/', MEDIA, show_index=False)
    if FONTS_DIR.exists():
        app.router.add_static('/fonts/', FONTS_DIR, show_index=False)
    return app


if __name__ == '__main__':
    port = int(os.environ.get('PORT', '8080'))
    web.run_app(create_app(), host='0.0.0.0', port=port, print=lambda s: print(s, flush=True))
