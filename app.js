const state = {
  categories: [],
  products: [],
  videos: [],
  settings: { store_name: 'BARON', tagline: 'TU ESTILO, A OTRA ALTURA.', whatsapp: '', instagram: '', address: '', hours: '' },
  activeCategory: 'all',
  search: '',
  sort: 'featured',
  auth: { authenticated: false, needs_setup: false, env_managed: false },
  adminMode: false,
  adminCategory: 'all',
  adminSearch: '',
  cart: JSON.parse(localStorage.getItem('baron_cart') || '[]'),
  selectedFile: null,
  selectedVideoFile: null,
};

const $ = (id) => document.getElementById(id);

function esc(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function formatPrice(val) {
  if (val === null || val === undefined || val === '') return null;
  return '$' + Number(val).toLocaleString('es-AR');
}

function catName(slug) {
  const found = state.categories.find((c) => c.slug === slug);
  return found ? found.name : slug;
}

function toast(msg) {
  const el = $('toast');
  el.textContent = msg;
  el.classList.remove('hidden');
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.add('hidden'), 2600);
}

async function bootstrap() {
  const res = await fetch('/api/bootstrap');
  const data = await res.json();
  state.categories = data.categories || [];
  state.products = data.products || [];
  state.videos = data.videos || [];
  state.settings = data.settings || state.settings;
  state.auth = data.auth || state.auth;
  populateCategorySelects();
  renderAll();
  if (window.location.pathname === '/admin') {
    if (state.auth.authenticated) toggleAdminMode(true);
    else openAuthModal();
  }
}

function populateCategorySelects() {
  const prodCat = $('prodCategory');
  const adminCat = $('adminCatFilter');
  prodCat.innerHTML = state.categories.map((c) => `<option value="${esc(c.slug)}">${esc(c.name)}</option>`).join('');
  adminCat.innerHTML = '<option value="all">Todos los rubros</option>' +
    state.categories.map((c) => `<option value="${esc(c.slug)}">${esc(c.name)}</option>`).join('');
}

function countsByCategory() {
  const map = {};
  for (const c of state.categories) map[c.slug] = 0;
  for (const p of state.products) {
    map[p.category] = (map[p.category] || 0) + 1;
  }
  return map;
}

function renderSettings() {
  const s = state.settings;
  $('topStoreName').textContent = s.store_name || 'BARON';
  $('heroBrand').textContent = s.store_name || 'BARON';
  $('heroTagline').textContent = s.tagline || 'TU ESTILO, A OTRA ALTURA.';
  $('footerBrand').textContent = s.store_name || 'BARON';
  $('footerTagline').textContent = s.tagline || 'TU ESTILO, A OTRA ALTURA.';

  const parts = [];
  if (s.address) parts.push(`<span>📍 ${esc(s.address)}</span>`);
  if (s.hours) parts.push(`<span>🕒 ${esc(s.hours)}</span>`);
  if (s.instagram) parts.push(`<span>📸 ${esc(s.instagram)}</span>`);
  if (s.whatsapp) parts.push(`<span>💬 WhatsApp: ${esc(s.whatsapp)}</span>`);
  if (!parts.length) {
    parts.push('<span>Catálogo online · Consultá disponibilidad por rubro</span>');
  }
  $('footerInfo').innerHTML = parts.join('');

  $('setStoreName').value = s.store_name || 'BARON';
  $('setTagline').value = s.tagline || 'TU ESTILO, A OTRA ALTURA.';
  $('setWhatsapp').value = s.whatsapp || '';
  $('setInstagram').value = s.instagram || '';
  $('setAddress').value = s.address || '';
  $('setHours').value = s.hours || '';
}

function renderAuthUI() {
  const isAdmin = Boolean(state.auth.authenticated);
  $('btnQuickUpload').classList.toggle('hidden', !isAdmin);
  $('btnToggleAdmin').classList.toggle('hidden', !isAdmin);
  $('btnAdminLogout').classList.toggle('hidden', !isAdmin);
  $('btnHeroUpload').classList.toggle('hidden', !isAdmin);
  if ($('btnStoreUploadVideo')) $('btnStoreUploadVideo').classList.toggle('hidden', !isAdmin);
  $('btnFooterAdmin').textContent = isAdmin ? 'Panel Tienda' : 'Acceso dueño';

  if (!isAdmin && state.adminMode) {
    toggleAdminMode(false);
  }

  const envManaged = Boolean(state.auth.env_managed);
  $('passwordFields').classList.toggle('hidden', envManaged);
  $('passwordActions').classList.toggle('hidden', envManaged);
  $('passwordEnvHint').textContent = envManaged
    ? 'La contraseña se administra desde la variable ADMIN_PASSWORD del servidor (Render / Railway).'
    : 'Solo quien tenga esta contraseña puede cargar, editar o eliminar productos.';

  const st = state.auth.storage;
  if ($('storageNotice') && st) {
    if (st.persistent) {
      $('storageNotice').innerHTML = `<span style="color:var(--acid);font-weight:600;">✓ ${esc(st.label)}</span>`;
    } else {
      $('storageNotice').innerHTML = `<span style="color:#fbbf24;font-weight:600;">⚠ ${esc(st.label)} Conectá una base PostgreSQL gratuita (variable DATABASE_URL, ej. Neon.tech) para conservar cambios de un día para otro.</span>`;
    }
  }
}

function renderCategoryStrip() {
  const counts = countsByCategory();
  const total = state.products.length;
  const pills = [
    `<button class="cat-pill ${state.activeCategory === 'all' ? 'active' : ''}" data-cat="all" type="button">Todos <span class="count">${total}</span></button>`,
    ...state.categories.map((c) => `
      <button class="cat-pill ${state.activeCategory === c.slug ? 'active' : ''}" data-cat="${esc(c.slug)}" type="button">
        ${esc(c.name)} <span class="count">${counts[c.slug] || 0}</span>
      </button>
    `),
  ];
  $('catStrip').innerHTML = pills.join('');
}

function renderHero() {
  const counts = countsByCategory();
  const activeRubros = Object.values(counts).filter((n) => n > 0).length;
  $('heroStats').innerHTML = `
    <div class="stat-item"><strong>${state.products.length}</strong><span>Productos cargados</span></div>
    <div class="stat-item"><strong>${state.categories.length}</strong><span>Rubros disponibles (${activeRubros} activos)</span></div>
    <div class="stat-item"><strong>${counts.promos || 0}</strong><span>Promos activas</span></div>
  `;

  const featured = state.products.filter((p) => p.featured).slice(0, 3);
  const picks = featured.length ? featured : state.products.slice(0, 3);
  $('heroShowcase').innerHTML = picks.map((p) => {
    const pr = formatPrice(p.price) || 'Consultar';
    const mediaHtml = p.image_url
      ? `<img src="${esc(p.image_url)}" alt="${esc(p.name)}" />`
      : `<video src="${esc(p.video_url)}" muted playsinline loop preload="metadata"></video>`;
    return `
      <article class="hero-card" data-detail="${p.id}">
        ${mediaHtml}
        <div class="hero-card-label">
          <span>${esc(p.name)}</span>
          <span>${esc(pr)}</span>
        </div>
      </article>
    `;
  }).join('');
}

function renderRubrosGrid() {
  const counts = countsByCategory();
  $('rubrosGrid').innerHTML = state.categories.map((c) => {
    const n = counts[c.slug] || 0;
    return `
      <button class="rubro-card ${state.activeCategory === c.slug ? 'active' : ''}" data-cat="${esc(c.slug)}" type="button">
        <div class="rubro-top">
          <span class="rubro-name">${esc(c.name)}</span>
          <span class="rubro-count">${n}</span>
        </div>
        <span class="rubro-sub">${n > 0 ? 'Ver productos cargados' : 'Listo para cargar productos'}</span>
      </button>
    `;
  }).join('');
}

function filteredProducts() {
  let list = [...state.products];
  if (state.activeCategory !== 'all') {
    list = list.filter((p) => p.category === state.activeCategory);
  }
  if (state.search) {
    const q = state.search.toLowerCase();
    list = list.filter((p) =>
      p.name.toLowerCase().includes(q) ||
      (p.description || '').toLowerCase().includes(q) ||
      (p.colors || '').toLowerCase().includes(q) ||
      catName(p.category).toLowerCase().includes(q)
    );
  }
  if (state.sort === 'newest') {
    list.sort((a, b) => b.id - a.id);
  } else if (state.sort === 'price_asc') {
    list.sort((a, b) => (a.price ?? 9e9) - (b.price ?? 9e9));
  } else if (state.sort === 'price_desc') {
    list.sort((a, b) => (b.price ?? -1) - (a.price ?? -1));
  } else {
    list.sort((a, b) => (b.featured - a.featured) || (b.id - a.id));
  }
  return list;
}

function renderCatalog() {
  const items = filteredProducts();
  const title = state.activeCategory === 'all' ? 'TODOS LOS PRODUCTOS' : catName(state.activeCategory).toUpperCase();
  $('catalogTitle').textContent = title;
  $('catalogKicker').textContent = `${items.length} ${items.length === 1 ? 'PRODUCTO' : 'PRODUCTOS'}`;

  if (!items.length) {
    $('productsGrid').innerHTML = '';
    $('emptyState').classList.remove('hidden');
    const targetCat = state.activeCategory !== 'all' ? state.activeCategory : 'remeras';
    const label = state.activeCategory !== 'all' ? catName(state.activeCategory) : 'la tienda';
    $('emptyState').innerHTML = `
      <h3>Todavía no hay productos cargados en ${esc(label)}</h3>
      <p>${state.search ? 'Probá limpiar el buscador o explorar otro rubro.' : 'Muy pronto vamos a sumar novedades en este rubro.'}</p>
      <div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap;">
        ${state.auth.authenticated ? `<button class="btn btn-acid" type="button" data-upload-cat="${esc(targetCat)}">+ Cargar producto en ${esc(catName(targetCat))}</button>` : ''}
        ${state.activeCategory !== 'all' || state.search ? '<button class="btn btn-ghost" type="button" id="btnEmptyReset">Ver todo el catálogo</button>' : ''}
      </div>
    `;
    return;
  }

  $('emptyState').classList.add('hidden');
  $('productsGrid').innerHTML = items.map((p) => {
    const priceStr = formatPrice(p.price);
    const oldStr = formatPrice(p.compare_price);
    const out = p.stock_status === 'sin_stock';
    const mediaEl = p.image_url
      ? `<img src="${esc(p.image_url)}" alt="${esc(p.name)}" loading="lazy" />`
      : `<video src="${esc(p.video_url)}" muted playsinline loop preload="metadata"></video>`;
    const hasVideoTag = p.video_url ? `<span class="tag tag-dark">▶ VIDEO</span>` : '';
    return `
      <article class="product-card">
        <div class="product-media" data-detail="${p.id}">
          ${mediaEl}
          <div class="media-badges">
            <div>${p.badge ? `<span class="tag tag-acid">${esc(p.badge)}</span>` : ''} ${hasVideoTag}</div>
            <div>${out ? '<span class="tag tag-out">SIN STOCK</span>' : p.stock_status === 'ultimas_unidades' ? '<span class="tag tag-dark">ÚLTIMAS</span>' : ''}</div>
          </div>
        </div>
        <div class="product-body">
          <span class="product-cat">${esc(catName(p.category))}</span>
          <h3 class="product-title" data-detail="${p.id}">${esc(p.name)}</h3>
          <div class="product-price-row">
            ${priceStr
              ? `<span class="price-now">${esc(priceStr)}</span>`
              : `<button class="price-consult-btn" type="button" data-consult-price="${p.id}">💬 Consultar precio</button>`}
            ${oldStr ? `<span class="price-old">${esc(oldStr)}</span>` : ''}
          </div>
          ${p.sizes ? `<div class="product-sizes">Talles: ${esc(p.sizes)}</div>` : ''}
          <div class="product-actions">
            <button class="btn btn-acid btn-sm" type="button" data-add-cart="${p.id}" ${out ? 'disabled' : ''}>
              ${out ? 'Sin stock' : '+ Agregar'}
            </button>
            <button class="btn btn-ghost btn-sm" type="button" data-detail="${p.id}">Ver</button>
          </div>
        </div>
      </article>
    `;
  }).join('');
}

function renderAdminTable() {
  let list = [...state.products];
  if (state.adminCategory !== 'all') {
    list = list.filter((p) => p.category === state.adminCategory);
  }
  if (state.adminSearch) {
    const q = state.adminSearch.toLowerCase();
    list = list.filter((p) => p.name.toLowerCase().includes(q) || (p.colors || '').toLowerCase().includes(q));
  }
  $('adminTableBody').innerHTML = list.map((p) => {
    const pr = formatPrice(p.price) || 'Consultar';
    const stockLabel = p.stock_status === 'sin_stock' ? 'Sin stock' : p.stock_status === 'ultimas_unidades' ? 'Últimas' : 'Disponible';
    return `
      <tr>
        <td>
          <div class="admin-prod-cell">
            ${p.image_url
              ? `<img class="admin-thumb" src="${esc(p.image_url)}" alt="${esc(p.name)}" />`
              : `<video class="admin-thumb" src="${esc(p.video_url)}" muted playsinline preload="metadata" style="object-fit:cover;"></video>`}
            <div>
              <strong>${esc(p.name)}</strong>
              ${p.badge ? `<span class="tag tag-acid" style="margin-left:6px;">${esc(p.badge)}</span>` : ''}
              <div class="muted-text" style="font-size:0.78rem;">${esc(p.sizes || 'Sin talles')} ${p.colors ? '· ' + esc(p.colors) : ''}</div>
            </div>
          </div>
        </td>
        <td>${esc(catName(p.category))}</td>
        <td><strong>${esc(pr)}</strong></td>
        <td>${esc(stockLabel)}</td>
        <td>${p.featured ? '★ Sí' : '—'}</td>
        <td>
          <div class="admin-row-actions">
            <button class="btn btn-ghost btn-xs" type="button" data-edit="${p.id}">Editar</button>
            <button class="btn btn-danger btn-xs" type="button" data-delete="${p.id}">Eliminar</button>
          </div>
        </td>
      </tr>
    `;
  }).join('') || '<tr><td colspan="6" style="text-align:center;color:var(--muted);padding:28px;">No hay productos con ese filtro.</td></tr>';
}

function renderCart() {
  const count = state.cart.reduce((acc, item) => acc + item.qty, 0);
  $('cartCount').textContent = count;

  if (!state.cart.length) {
    $('cartBody').innerHTML = '<p class="muted-text" style="padding:20px 0;">Todavía no agregaste productos a tu pedido.</p>';
    $('cartFoot').innerHTML = '';
    return;
  }

  let knownTotal = 0;
  let hasConsult = false;
  $('cartBody').innerHTML = state.cart.map((item, idx) => {
    const p = state.products.find((x) => x.id === item.id);
    if (!p) return '';
    if (p.price != null) knownTotal += p.price * item.qty;
    else hasConsult = true;
    const pr = formatPrice(p.price) || 'Consultar';
    return `
      <div class="cart-item">
        ${p.image_url
          ? `<img src="${esc(p.image_url)}" alt="${esc(p.name)}" />`
          : `<video src="${esc(p.video_url)}" muted playsinline preload="metadata" style="width:62px;height:74px;object-fit:cover;border-radius:8px;"></video>`}
        <div>
          <strong>${esc(p.name)}</strong>
          <div class="muted-text" style="font-size:0.82rem;">${esc(pr)} ${item.size ? '· Talle ' + esc(item.size) : ''} · Cant: ${item.qty}</div>
        </div>
        <button class="btn btn-ghost btn-xs" type="button" data-remove-cart="${idx}">Quitar</button>
      </div>
    `;
  }).join('');

  const summaryLine = knownTotal > 0
    ? `Subtotal estimado: ${formatPrice(knownTotal)}${hasConsult ? ' (+ artículos a consultar)' : ''}`
    : 'Precios a consultar';

  const waDigits = (state.settings.whatsapp || '').replace(/\D/g, '');
  const waBtn = waDigits
    ? `<button class="btn btn-acid" type="button" id="btnSendWhatsApp">Enviar pedido por WhatsApp</button>`
    : '';

  $('cartFoot').innerHTML = `
    <div style="font-weight:700;">${esc(summaryLine)}</div>
    ${waBtn}
    <button class="btn btn-outline" type="button" id="btnCopyOrder">Copiar detalle del pedido</button>
    <button class="btn btn-ghost btn-sm" type="button" id="btnClearCart">Vaciar selección</button>
  `;
}

function renderVideos() {
  const isAdmin = Boolean(state.auth.authenticated);
  const buildCard = (v, showDelete) => `
    <article class="video-card">
      <div class="video-frame">
        <video controls playsinline preload="metadata" ${v.poster_url ? `poster="${esc(v.poster_url)}"` : ''}>
          <source src="${esc(v.video_url)}" />
        </video>
      </div>
      <div class="video-meta">
        <span class="tag tag-acid">${esc(v.badge || 'PROMO')}</span>
        <h3>${esc(v.title)}</h3>
        <p>${esc(v.description || '')}</p>
        ${showDelete ? `<button class="btn btn-danger btn-xs" type="button" data-delete-video="${v.id}" style="margin-top:10px;">Eliminar video</button>` : ''}
      </div>
    </article>
  `;

  if ($('videosGrid')) {
    $('videosGrid').innerHTML = state.videos.length
      ? state.videos.map((v) => buildCard(v, false)).join('')
      : '<p class="muted-text">Todavía no hay videos cargados.</p>';
  }
  if ($('adminVideosGrid')) {
    $('adminVideosGrid').innerHTML = state.videos.length
      ? state.videos.map((v) => buildCard(v, isAdmin)).join('')
      : '<p class="muted-text">Subí tu primer video MP4 arriba.</p>';
  }
}

function renderAll() {
  renderSettings();
  renderAuthUI();
  renderCategoryStrip();
  renderHero();
  renderRubrosGrid();
  renderCatalog();
  renderVideos();
  renderAdminTable();
  renderCart();
}

function setCategory(slug, scrollToCatalog = false) {
  state.activeCategory = slug;
  renderCategoryStrip();
  renderRubrosGrid();
  renderCatalog();
  if (scrollToCatalog) {
    $('catalogSection').scrollIntoView({ behavior: 'smooth' });
  }
}

function toggleAdminMode(force) {
  if (!state.auth.authenticated && force !== false) {
    openAuthModal();
    return;
  }
  state.adminMode = typeof force === 'boolean' ? force : !state.adminMode;
  $('storeView').classList.toggle('hidden', state.adminMode);
  $('adminView').classList.toggle('hidden', !state.adminMode);
  $('btnToggleAdmin').classList.toggle('active', state.adminMode);
  $('adminToggleLabel').textContent = state.adminMode ? 'Ver Tienda' : 'Panel Tienda';
  if (state.adminMode) renderAdminTable();
}

function openAuthModal() {
  if (state.auth.ephemeral_blocked) {
    $('authModalTitle').textContent = 'Configurá ADMIN_PASSWORD en Render';
    $('authModalDesc').textContent = 'Estás en Render sin disco persistente ni contraseña de servidor. Para que nadie pueda crear una clave desde la web, agregá la variable ADMIN_PASSWORD en Render → Environment (y DATABASE_URL para guardar datos).';
    $('authPwLabel').closest('.field').classList.add('hidden');
    $('authConfirmWrap').classList.add('hidden');
    $('authPassword').required = false;
    $('authPasswordConfirm').required = false;
    $('btnSubmitAuth').classList.add('hidden');
    $('authModal').classList.remove('hidden');
    return;
  }
  $('authPwLabel').closest('.field').classList.remove('hidden');
  $('btnSubmitAuth').classList.remove('hidden');
  $('authPassword').required = true;
  const setup = Boolean(state.auth.needs_setup);
  $('authModalTitle').textContent = setup ? 'Crear contraseña de administrador' : 'Ingresar al panel BARON';
  $('authModalDesc').textContent = setup
    ? 'Es la primera vez que abrís el panel. Creá una contraseña privada para que solo vos puedas editar la tienda.'
    : 'Ingresá tu contraseña para cargar, editar o eliminar productos.';
  $('authPwLabel').textContent = setup ? 'Elegí una contraseña (mín. 4 caracteres)' : 'Contraseña';
  $('authConfirmWrap').classList.toggle('hidden', !setup);
  $('authPasswordConfirm').required = setup;
  $('btnSubmitAuth').textContent = setup ? 'Guardar y entrar' : 'Entrar';
  $('authPassword').value = '';
  $('authPasswordConfirm').value = '';
  $('authModal').classList.remove('hidden');
  setTimeout(() => $('authPassword').focus(), 40);
}

function syncSizeChipsFromInput() {
  const current = $('prodSizes').value.split(',').map((s) => s.trim()).filter(Boolean);
  document.querySelectorAll('#sizeChips .chip').forEach((ch) => {
    ch.classList.toggle('active', current.includes(ch.dataset.size));
  });
}

function openProductModal(product = null, defaultCategory = null) {
  state.selectedFile = null;
  state.selectedVideoFile = null;
  $('prodImage').value = '';
  if ($('prodVideo')) $('prodVideo').value = '';
  $('prodId').value = product ? product.id : '';
  $('productModalTitle').textContent = product ? 'Editar producto' : 'Cargar nuevo producto';
  $('prodName').value = product ? product.name : '';
  $('prodCategory').value = product ? product.category : (defaultCategory || (state.activeCategory !== 'all' ? state.activeCategory : 'remeras'));
  $('prodBadge').value = product ? (product.badge || '') : '';
  $('prodPrice').value = product && product.price != null ? product.price : '';
  $('prodComparePrice').value = product && product.compare_price != null ? product.compare_price : '';
  $('prodColors').value = product ? (product.colors || '') : '';
  $('prodStock').value = product ? (product.stock_status || 'disponible') : 'disponible';
  $('prodSizes').value = product ? (product.sizes || '') : '';
  $('prodDescription').value = product ? (product.description || '') : '';
  $('prodFeatured').checked = Boolean(product && product.featured);
  syncSizeChipsFromInput();

  $('imagePreview').src = '';
  $('imagePreview').classList.add('hidden');
  $('dropVideoPreview').src = '';
  $('dropVideoPreview').classList.add('hidden');

  if (product && product.image_url) {
    $('imagePreview').src = product.image_url;
    $('imagePreview').classList.remove('hidden');
    $('dropzonePlaceholder').classList.add('hidden');
    $('btnChangePhoto').classList.remove('hidden');
  } else if (product && product.video_url) {
    $('dropVideoPreview').src = product.video_url;
    $('dropVideoPreview').classList.remove('hidden');
    $('dropzonePlaceholder').classList.add('hidden');
    $('btnChangePhoto').classList.remove('hidden');
  } else {
    $('dropzonePlaceholder').classList.remove('hidden');
    $('btnChangePhoto').classList.add('hidden');
  }

  $('productModal').classList.remove('hidden');
}

function handleChosenFile(file) {
  const isImg = file && file.type.startsWith('image/');
  const isVid = file && (file.type.startsWith('video/') || /\.(mp4|webm|mov)$/i.test(file.name || ''));
  if (!isImg && !isVid) {
    toast('Elegí una imagen o un video MP4 válido.');
    return;
  }
  if (isVid) {
    state.selectedFile = null;
    state.selectedVideoFile = file;
    $('imagePreview').src = '';
    $('imagePreview').classList.add('hidden');
    $('dropVideoPreview').src = URL.createObjectURL(file);
    $('dropVideoPreview').classList.remove('hidden');
    $('dropzonePlaceholder').classList.add('hidden');
    $('btnChangePhoto').classList.remove('hidden');
    return;
  }
  state.selectedFile = file;
  const reader = new FileReader();
  reader.onload = (ev) => {
    $('dropVideoPreview').src = '';
    $('dropVideoPreview').classList.add('hidden');
    $('imagePreview').src = ev.target.result;
    $('imagePreview').classList.remove('hidden');
    $('dropzonePlaceholder').classList.add('hidden');
    $('btnChangePhoto').classList.remove('hidden');
  };
  reader.readAsDataURL(file);
}

function openDetailModal(pid) {
  const p = state.products.find((x) => x.id === pid);
  if (!p) return;
  const pr = formatPrice(p.price);
  const old = formatPrice(p.compare_price);
  const sizeList = (p.sizes || '').split(',').map((s) => s.trim()).filter(Boolean);
  const detailMedia = p.video_url
    ? `<video controls playsinline preload="metadata" ${p.image_url ? `poster="${esc(p.image_url)}"` : ''}><source src="${esc(p.video_url)}" /></video>`
    : `<img src="${esc(p.image_url)}" alt="${esc(p.name)}" />`;
  $('detailBody').innerHTML = `
    <div class="detail-img">${detailMedia}</div>
    <div class="detail-info">
      <div style="display:flex;gap:8px;align-items:center;">
        <span class="section-kicker" style="margin:0;">${esc(catName(p.category))}</span>
        ${p.badge ? `<span class="tag tag-acid">${esc(p.badge)}</span>` : ''}
      </div>
      <h2>${esc(p.name)}</h2>
      <div class="product-price-row">
        ${pr
          ? `<span class="price-now">${esc(pr)}</span>`
          : `<button class="price-consult-btn" type="button" data-consult-price="${p.id}">💬 Consultar precio</button>`}
        ${old ? `<span class="price-old">${esc(old)}</span>` : ''}
      </div>
      <p class="muted-text">${esc(p.description || 'Consultá disponibilidad en BARON.')}</p>
      ${p.colors ? `<div class="muted-text"><strong>Colores:</strong> ${esc(p.colors)}</div>` : ''}
      ${sizeList.length ? `
        <div>
          <div style="font-size:0.84rem;color:var(--muted);margin-bottom:6px;">Elegí talle:</div>
          <div class="size-chips" id="detailSizes">
            ${sizeList.map((s, i) => `<button type="button" class="chip ${i === 0 ? 'active' : ''}" data-detail-size="${esc(s)}">${esc(s)}</button>`).join('')}
          </div>
        </div>
      ` : ''}
      <div style="display:flex;gap:10px;margin-top:8px;flex-wrap:wrap;">
        <button class="btn btn-acid" type="button" id="btnDetailAdd" ${p.stock_status === 'sin_stock' ? 'disabled' : ''}>
          ${p.stock_status === 'sin_stock' ? 'Sin stock' : '+ Agregar a mi pedido'}
        </button>
        ${state.auth.authenticated ? '<button class="btn btn-ghost" type="button" id="btnDetailEdit">Editar producto</button>' : ''}
      </div>
    </div>
  `;
  $('detailModal').classList.remove('hidden');

  let chosenSize = sizeList[0] || '';
  document.querySelectorAll('#detailSizes .chip').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#detailSizes .chip').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      chosenSize = btn.dataset.detailSize;
    });
  });

  $('btnDetailAdd').addEventListener('click', () => {
    addToCart(p.id, chosenSize);
    $('detailModal').classList.add('hidden');
  });
  const editBtn = $('btnDetailEdit');
  if (editBtn) {
    editBtn.addEventListener('click', () => {
      $('detailModal').classList.add('hidden');
      openProductModal(p);
    });
  }
}

function consultProductPrice(pid) {
  const p = state.products.find((x) => x.id === pid);
  if (!p) return;
  const store = state.settings.store_name || 'BARON';
  const msg = `Hola *${store}*! Quiero consultar el precio de: *${p.name}*`;
  const waDigits = (state.settings.whatsapp || '').replace(/\D/g, '');
  if (waDigits) {
    window.open(`https://wa.me/${waDigits}?text=${encodeURIComponent(msg)}`, '_blank', 'noopener');
    return;
  }
  const ig = (state.settings.instagram || '').trim().replace(/^@/, '');
  if (ig) {
    if (navigator.clipboard) navigator.clipboard.writeText(msg).catch(() => {});
    toast(`Mensaje copiado · Consultanos por Instagram @${ig}`);
    window.open(`https://instagram.com/${encodeURIComponent(ig)}`, '_blank', 'noopener');
    return;
  }
  addToCart(p.id);
  $('detailModal').classList.add('hidden');
  $('cartDrawer').classList.remove('hidden');
  toast(`"${p.name}" agregado a tu consulta`);
}

function addToCart(pid, size = '') {
  const p = state.products.find((x) => x.id === pid);
  if (!p || p.stock_status === 'sin_stock') return;
  const chosenSize = size || ((p.sizes || '').split(',')[0] || '').trim();
  const existing = state.cart.find((item) => item.id === pid && item.size === chosenSize);
  if (existing) existing.qty += 1;
  else state.cart.push({ id: pid, size: chosenSize, qty: 1 });
  localStorage.setItem('baron_cart', JSON.stringify(state.cart));
  renderCart();
  toast(`Agregaste "${p.name}"`);
}

function buildOrderMessage() {
  const lines = [`Hola *${state.settings.store_name || 'BARON'}*! Quiero consultar por:`];
  for (const item of state.cart) {
    const p = state.products.find((x) => x.id === item.id);
    if (!p) continue;
    const pr = formatPrice(p.price) || 'Consultar';
    lines.push(`• ${item.qty}x ${p.name}${item.size ? ` (Talle ${item.size})` : ''} — ${pr}`);
  }
  return lines.join('\n');
}

// EVENT LISTENERS
document.addEventListener('click', async (e) => {
  const catBtn = e.target.closest('[data-cat]');
  if (catBtn) {
    setCategory(catBtn.dataset.cat, catBtn.classList.contains('rubro-card'));
    return;
  }
  const upCat = e.target.closest('[data-upload-cat]');
  if (upCat) {
    openProductModal(null, upCat.dataset.uploadCat);
    return;
  }
  if (e.target.closest('#btnEmptyReset') || e.target.closest('#btnResetFilters')) {
    state.search = '';
    $('searchInput').value = '';
    setCategory('all');
    return;
  }
  const det = e.target.closest('[data-detail]');
  if (det) {
    openDetailModal(Number(det.dataset.detail));
    return;
  }
  const consult = e.target.closest('[data-consult-price]');
  if (consult) {
    consultProductPrice(Number(consult.dataset.consultPrice));
    return;
  }
  const add = e.target.closest('[data-add-cart]');
  if (add) {
    addToCart(Number(add.dataset.addCart));
    return;
  }
  const edit = e.target.closest('[data-edit]');
  if (edit) {
    const p = state.products.find((x) => x.id === Number(edit.dataset.edit));
    if (p) openProductModal(p);
    return;
  }
  const del = e.target.closest('[data-delete]');
  if (del) {
    const id = Number(del.dataset.delete);
    const p = state.products.find((x) => x.id === id);
    if (!p || !confirm(`¿Eliminar "${p.name}" del catálogo?`)) return;
    const res = await fetch(`/api/products/${id}`, { method: 'DELETE' });
    if (res.ok) {
      state.products = state.products.filter((x) => x.id !== id);
      state.cart = state.cart.filter((x) => x.id !== id);
      localStorage.setItem('baron_cart', JSON.stringify(state.cart));
      renderAll();
      toast('Producto eliminado');
    }
    return;
  }
  const delVid = e.target.closest('[data-delete-video]');
  if (delVid) {
    const id = Number(delVid.dataset.deleteVideo);
    const v = state.videos.find((x) => x.id === id);
    if (!v || !confirm(`¿Eliminar el video "${v.title}"?`)) return;
    const res = await fetch(`/api/videos/${id}`, { method: 'DELETE' });
    if (res.ok) {
      state.videos = state.videos.filter((x) => x.id !== id);
      renderVideos();
      toast('Video eliminado');
    }
    return;
  }
  const rmCart = e.target.closest('[data-remove-cart]');
  if (rmCart) {
    state.cart.splice(Number(rmCart.dataset.removeCart), 1);
    localStorage.setItem('baron_cart', JSON.stringify(state.cart));
    renderCart();
    return;
  }
  if (e.target.closest('#btnClearCart')) {
    state.cart = [];
    localStorage.setItem('baron_cart', '[]');
    renderCart();
    return;
  }
  if (e.target.closest('#btnCopyOrder')) {
    await navigator.clipboard.writeText(buildOrderMessage());
    toast('Detalle copiado para enviar');
    return;
  }
  if (e.target.closest('#btnSendWhatsApp')) {
    const digits = (state.settings.whatsapp || '').replace(/\D/g, '');
    if (digits) {
      window.open(`https://wa.me/${digits}?text=${encodeURIComponent(buildOrderMessage())}`, '_blank', 'noopener');
    }
    return;
  }
});

$('searchInput').addEventListener('input', (e) => {
  state.search = e.target.value.trim();
  renderCatalog();
});

$('sortSelect').addEventListener('change', (e) => {
  state.sort = e.target.value;
  renderCatalog();
});

$('btnExplore').addEventListener('click', () => $('catalogSection').scrollIntoView({ behavior: 'smooth' }));
$('btnHeroPromos').addEventListener('click', () => setCategory('promos', true));
$('btnHeroUpload').addEventListener('click', () => openProductModal());
$('btnQuickUpload').addEventListener('click', () => openProductModal());
$('btnAdminNew').addEventListener('click', () => openProductModal());
$('btnToggleAdmin').addEventListener('click', () => toggleAdminMode());
$('btnBackToStore').addEventListener('click', () => toggleAdminMode(false));
$('btnFooterAdmin').addEventListener('click', () => {
  if (state.auth.authenticated) toggleAdminMode(true);
  else openAuthModal();
});
$('btnAdminLogout').addEventListener('click', async () => {
  await fetch('/api/auth/logout', { method: 'POST' });
  state.auth.authenticated = false;
  toggleAdminMode(false);
  renderAll();
  if (window.location.pathname === '/admin') history.replaceState(null, '', '/');
  toast('Sesión cerrada');
});
$('closeAuthModal').addEventListener('click', () => $('authModal').classList.add('hidden'));
$('btnCancelAuth').addEventListener('click', () => $('authModal').classList.add('hidden'));
$('authForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const pw = $('authPassword').value;
  if (state.auth.needs_setup && pw !== $('authPasswordConfirm').value) {
    toast('Las contraseñas no coinciden.');
    return;
  }
  const res = await fetch('/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ password: pw }),
  });
  const data = await res.json();
  if (!res.ok) {
    toast(data.error || 'No se pudo iniciar sesión.');
    return;
  }
  state.auth.authenticated = true;
  state.auth.needs_setup = false;
  $('authModal').classList.add('hidden');
  renderAuthUI();
  toggleAdminMode(true);
  toast('Bienvenido al panel BARON');
});

$('passwordForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const res = await fetch('/api/auth/change-password', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      current_password: $('curAdminPw').value,
      new_password: $('newAdminPw').value,
    }),
  });
  const data = await res.json();
  if (!res.ok) {
    toast(data.error || 'No se pudo cambiar la contraseña.');
    return;
  }
  $('curAdminPw').value = '';
  $('newAdminPw').value = '';
  toast('Contraseña actualizada');
});

$('btnCart').addEventListener('click', () => $('cartDrawer').classList.remove('hidden'));
$('closeCartDrawer').addEventListener('click', () => $('cartDrawer').classList.add('hidden'));
$('cartDrawer').addEventListener('click', (e) => {
  if (e.target === $('cartDrawer')) $('cartDrawer').classList.add('hidden');
});

$('closeDetailModal').addEventListener('click', () => $('detailModal').classList.add('hidden'));
$('detailModal').addEventListener('click', (e) => {
  if (e.target === $('detailModal')) $('detailModal').classList.add('hidden');
});

$('closeProductModal').addEventListener('click', () => $('productModal').classList.add('hidden'));
$('btnCancelProduct').addEventListener('click', () => $('productModal').classList.add('hidden'));

// Dropzone
$('dropzone').addEventListener('click', () => $('prodImage').click());
$('btnChangePhoto').addEventListener('click', (e) => {
  e.stopPropagation();
  $('prodImage').click();
});
$('prodImage').addEventListener('change', (e) => {
  if (e.target.files[0]) handleChosenFile(e.target.files[0]);
});
$('dropzone').addEventListener('dragover', (e) => {
  e.preventDefault();
  $('dropzone').classList.add('dragover');
});
$('dropzone').addEventListener('dragleave', () => $('dropzone').classList.remove('dragover'));
$('dropzone').addEventListener('drop', (e) => {
  e.preventDefault();
  $('dropzone').classList.remove('dragover');
  if (e.dataTransfer.files[0]) handleChosenFile(e.dataTransfer.files[0]);
});

// Size chips
document.querySelectorAll('#sizeChips .chip').forEach((chip) => {
  chip.addEventListener('click', () => {
    const val = chip.dataset.size;
    const list = $('prodSizes').value.split(',').map((s) => s.trim()).filter(Boolean);
    const idx = list.indexOf(val);
    if (idx >= 0) list.splice(idx, 1);
    else list.push(val);
    $('prodSizes').value = list.join(', ');
    syncSizeChipsFromInput();
  });
});
$('prodSizes').addEventListener('input', syncSizeChipsFromInput);

// Save product
$('prodVideo').addEventListener('change', (e) => {
  if (e.target.files[0]) state.selectedVideoFile = e.target.files[0];
});

$('productForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const id = $('prodId').value;
  if (!id && !state.selectedFile && !state.selectedVideoFile) {
    toast('Subí una foto o un video MP4 para el nuevo producto.');
    return;
  }

  const fd = new FormData();
  fd.append('name', $('prodName').value.trim());
  fd.append('category', $('prodCategory').value);
  fd.append('badge', $('prodBadge').value);
  fd.append('price', $('prodPrice').value);
  fd.append('compare_price', $('prodComparePrice').value);
  fd.append('colors', $('prodColors').value.trim());
  fd.append('stock_status', $('prodStock').value);
  fd.append('sizes', $('prodSizes').value.trim());
  fd.append('description', $('prodDescription').value.trim());
  fd.append('featured', $('prodFeatured').checked ? '1' : '0');
  if (state.selectedFile) fd.append('image', state.selectedFile);
  if (state.selectedVideoFile) fd.append('video', state.selectedVideoFile);

  const btn = $('btnSaveProduct');
  btn.disabled = true;
  btn.textContent = 'Guardando...';
  try {
    const res = await fetch(id ? `/api/products/${id}` : '/api/products', {
      method: id ? 'PUT' : 'POST',
      body: fd,
    });
    const data = await res.json();
    if (!res.ok) {
      toast(data.error || 'No se pudo guardar.');
      return;
    }
    if (id) {
      state.products = state.products.map((p) => (p.id === data.product.id ? data.product : p));
      toast('Producto actualizado');
    } else {
      state.products.unshift(data.product);
      toast('Producto cargado en ' + catName(data.product.category));
    }
    $('productModal').classList.add('hidden');
    renderAll();
  } finally {
    btn.disabled = false;
    btn.textContent = 'Guardar producto';
  }
});

// Admin tabs & filters
function activateAdminTab(tab) {
  document.querySelectorAll('.admin-tabs .tab-btn').forEach((b) => b.classList.toggle('active', b.dataset.tab === tab));
  $('tabInventory').classList.toggle('hidden', tab !== 'inventory');
  $('tabVideos').classList.toggle('hidden', tab !== 'videos');
  $('tabSettings').classList.toggle('hidden', tab !== 'settings');
}

document.querySelectorAll('.admin-tabs .tab-btn').forEach((btn) => {
  btn.addEventListener('click', () => activateAdminTab(btn.dataset.tab));
});

if ($('btnStoreUploadVideo')) {
  $('btnStoreUploadVideo').addEventListener('click', () => {
    toggleAdminMode(true);
    activateAdminTab('videos');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });
}

$('videoUploadForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const vFile = $('promoVideoFile').files[0];
  if (!vFile) {
    toast('Elegí un archivo MP4 para subir.');
    return;
  }
  const fd = new FormData();
  fd.append('video', vFile);
  const poster = $('promoVideoPoster').files[0];
  if (poster) fd.append('poster', poster);
  fd.append('title', $('promoVideoTitle').value.trim());
  fd.append('badge', $('promoVideoBadge').value);
  fd.append('description', $('promoVideoDesc').value.trim());

  const btn = $('btnUploadPromoVideo');
  btn.disabled = true;
  btn.textContent = 'Subiendo video...';
  try {
    const res = await fetch('/api/videos', { method: 'POST', body: fd });
    const data = await res.json();
    if (!res.ok) {
      toast(data.error || 'No se pudo subir el video.');
      return;
    }
    state.videos.unshift(data.video);
    $('videoUploadForm').reset();
    renderVideos();
    toast('Video promocional publicado');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Subir video MP4';
  }
});
$('adminCatFilter').addEventListener('change', (e) => {
  state.adminCategory = e.target.value;
  renderAdminTable();
});
$('adminSearch').addEventListener('input', (e) => {
  state.adminSearch = e.target.value.trim();
  renderAdminTable();
});

// Save settings
$('settingsForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const payload = {
    store_name: $('setStoreName').value.trim(),
    tagline: $('setTagline').value.trim(),
    whatsapp: $('setWhatsapp').value.trim(),
    instagram: $('setInstagram').value.trim(),
    address: $('setAddress').value.trim(),
    hours: $('setHours').value.trim(),
  };
  const res = await fetch('/api/settings', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (res.ok) {
    state.settings = data.settings;
    renderSettings();
    toast('Datos de la tienda guardados');
  }
});

bootstrap();
