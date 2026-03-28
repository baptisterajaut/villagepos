async function loadOrders() {
    const resp = await fetch('/api/orders');
    const orders = await resp.json();
    const el = document.getElementById('orders-list');
    if (orders.length === 0) {
        el.innerHTML = `<p style="color:#888">${t('order.empty')}</p>`;
        return;
    }
    el.innerHTML = orders.map(o => {
        const statusClass = o.status === 'served' ? 'status-served' : 'status-pending';
        const statusText = o.status === 'served' ? t('order.served') : t('order.pending');
        const items = o.items.map(i => `${i.quantity}× ${i.product_name}`).join(', ');
        const time = new Date(o.created_at).toLocaleTimeString();
        return `<div style="padding:0.5rem 0; border-bottom:1px solid #eee;">
            <span class="${statusClass}">${statusText}</span>
            <span style="margin-left:0.5rem;">${items}</span>
            <span style="float:right; color:#888;">${time}</span>
        </div>`;
    }).join('');
}

async function loadStock() {
    const resp = await fetch('/api/products');
    const products = await resp.json();
    document.getElementById('stock-table').innerHTML = products.map(p =>
        `<tr><td>${p.name}</td><td>${p.unlimited ? '∞' : p.stock}</td></tr>`
    ).join('');
}

function loadAll() { loadOrders(); loadStock(); }

const evtSource = new EventSource('/api/stream');
evtSource.addEventListener('new_order', loadAll);
evtSource.addEventListener('order_served', loadAll);
evtSource.addEventListener('stock_update', loadAll);

loadAll();
