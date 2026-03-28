let products = [];
let history = []; // stack of product_id additions for undo
let overbooking = false;

async function checkSession() {
    const resp = await fetch('/api/sessions/current');
    if (resp.ok) {
        document.getElementById('no-session').style.display = 'none';
        document.getElementById('checkout-ui').style.display = '';
        loadProducts();
    } else {
        document.getElementById('no-session').style.display = '';
        document.getElementById('checkout-ui').style.display = 'none';
    }
}

async function openSession() {
    await fetch('/api/sessions', { method: 'POST' });
    checkSession();
}

async function loadProducts() {
    const resp = await fetch('/api/products');
    products = await resp.json();
    renderGrid();
    renderOverbookingBtn();
}

function toggleOverbooking() {
    overbooking = !overbooking;
    renderOverbookingBtn();
    renderGrid();
}

function renderOverbookingBtn() {
    const btn = document.getElementById('btn-overbooking');
    if (overbooking) {
        btn.textContent = t('checkout.overbooking_on');
        btn.className = 'btn btn-danger';
    } else {
        btn.textContent = t('checkout.overbooking_off');
        btn.className = 'btn btn-secondary';
    }
}

function getCart() {
    const cart = {};
    for (const pid of history) {
        cart[pid] = (cart[pid] || 0) + 1;
    }
    return cart;
}

function renderGrid() {
    const cart = getCart();
    const grid = document.getElementById('product-grid');
    grid.innerHTML = products.map(p => {
        const qty = cart[p.id] || 0;
        const remaining = p.unlimited ? null : p.stock - qty;
        const outOfStock = !overbooking && !p.unlimited && remaining <= 0;
        const disabled = outOfStock ? 'disabled' : '';
        const stockLabel = p.unlimited ? '∞' : remaining;
        return `<div class="product-card ${qty ? 'selected' : ''} ${disabled}"
                     onclick="${outOfStock ? '' : `addProduct(${p.id})`}">
            <div class="stock-badge">${stockLabel}</div>
            <div class="name">${p.name}</div>
            <div class="qty">${qty || ''}</div>
        </div>`;
    }).join('');
}

function addProduct(id) {
    history.push(id);
    updateUI();
}

function undoLast() {
    if (history.length === 0) return;
    history.pop();
    updateUI();
}

function cancelOrder() {
    if (history.length === 0) return;
    if (!confirm(t('order.reset_confirm'))) return;
    history = [];
    updateUI();
}

function formatCents(cents) {
    return (cents / 100).toFixed(2).replace('.', ',') + ' €';
}

function updateUI() {
    const cart = getCart();
    const hasItems = history.length > 0;

    renderGrid();

    document.getElementById('btn-undo').disabled = !hasItems;
    document.getElementById('btn-cancel').disabled = !hasItems;
    document.getElementById('btn-validate').disabled = !hasItems;

    const cartDiv = document.getElementById('cart');
    const itemsDiv = document.getElementById('cart-items');
    const totalEl = document.getElementById('cart-total');

    if (!hasItems) {
        cartDiv.style.display = 'none';
        return;
    }

    cartDiv.style.display = '';
    let total = 0;
    itemsDiv.innerHTML = Object.entries(cart).map(([pid, qty]) => {
        const p = products.find(x => x.id === parseInt(pid));
        const lineTotal = (p.sale_price || 0) * qty;
        total += lineTotal;
        return `<div class="cart-item">
            <span>${qty}× ${p.name}</span>
            <span>${p.sale_price ? formatCents(lineTotal) : ''}</span>
        </div>`;
    }).join('');
    totalEl.textContent = formatCents(total);
}

function validateOrder() {
    if (history.length === 0) return;
    const cart = getCart();
    let total = 0;
    const lines = Object.entries(cart).map(([pid, qty]) => {
        const p = products.find(x => x.id === parseInt(pid));
        total += (p.sale_price || 0) * qty;
        return `${qty}× ${p.name}`;
    });
    document.getElementById('confirm-items').innerHTML = lines.join('<br>');
    document.getElementById('confirm-total').textContent = formatCents(total);
    document.getElementById('confirm-overlay').style.display = '';
}

function dismissConfirm() {
    document.getElementById('confirm-overlay').style.display = 'none';
}

async function submitOrder() {
    document.getElementById('confirm-overlay').style.display = 'none';
    const cart = getCart();
    const items = Object.entries(cart)
        .map(([pid, qty]) => ({ product_id: parseInt(pid), quantity: qty }));

    const resp = await fetch('/api/orders', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ items }),
    });

    if (resp.ok) {
        const order = await resp.json();
        document.getElementById('success-items').innerHTML = order.items
            .map(i => `${i.quantity}× ${i.product_name}`)
            .join('<br>');
        document.getElementById('success-total').textContent = formatCents(order.total);
        document.getElementById('success-overlay').style.display = '';
    }
}

function newOrder() {
    document.getElementById('success-overlay').style.display = 'none';
    history = [];
    updateUI();
}

const evtSource = new EventSource('/api/stream');
evtSource.addEventListener('session_changed', () => checkSession());
evtSource.addEventListener('stock_update', () => loadProducts());

checkSession();
