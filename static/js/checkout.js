let products = [];
let cart = {}; // {product_id: quantity}

async function loadProducts() {
    const resp = await fetch('/api/products');
    products = await resp.json();
    renderGrid();
}

function renderGrid() {
    const grid = document.getElementById('product-grid');
    grid.innerHTML = products.map(p => `
        <div class="product-card ${cart[p.id] ? 'selected' : ''}" onclick="toggleProduct(${p.id})">
            <div class="name">${p.name}</div>
            <div class="qty">${cart[p.id] || 0}</div>
        </div>
    `).join('');
}

function toggleProduct(id) {
    if (!cart[id]) cart[id] = 0;
    cart[id]++;
    updateUI();
}

function updateUI() {
    renderGrid();
    const items = Object.entries(cart).filter(([_, q]) => q > 0);
    const cartDiv = document.getElementById('cart');
    const itemsDiv = document.getElementById('cart-items');
    const btn = document.getElementById('btn-validate');

    if (items.length === 0) {
        cartDiv.style.display = 'none';
        btn.disabled = true;
        return;
    }

    cartDiv.style.display = 'block';
    btn.disabled = false;
    itemsDiv.innerHTML = items.map(([pid, qty]) => {
        const p = products.find(x => x.id === parseInt(pid));
        return `<div class="cart-item">
            <span>${p.name} × ${qty}</span>
            <span>
                <button class="btn btn-secondary" onclick="event.stopPropagation(); adjustQty(${pid}, -1)">−</button>
                <button class="btn btn-secondary" onclick="event.stopPropagation(); adjustQty(${pid}, 1)">+</button>
            </span>
        </div>`;
    }).join('');
}

function adjustQty(pid, delta) {
    cart[pid] = (cart[pid] || 0) + delta;
    if (cart[pid] <= 0) delete cart[pid];
    updateUI();
}

async function validateOrder() {
    const items = Object.entries(cart)
        .filter(([_, q]) => q > 0)
        .map(([pid, q]) => ({ product_id: parseInt(pid), quantity: q }));

    if (items.length === 0) return;

    const resp = await fetch('/api/orders', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ items }),
    });

    if (resp.ok) {
        cart = {};
        updateUI();
    }
}

loadProducts();
