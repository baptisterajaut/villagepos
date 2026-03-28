async function loadOrders() {
    const resp = await fetch('/api/orders');
    const orders = await resp.json();
    const el = document.getElementById('orders-list');
    if (orders.length === 0) {
        el.innerHTML = `<p style="color:#888">${t('order.empty')}</p>`;
        return;
    }
    el.innerHTML = orders.map(o => {
        let statusText, statusClass;
        if (o.is_fully_served) {
            statusText = t('order.served');
            statusClass = 'status-served';
        } else if (o.items.some(i => i.served > 0)) {
            statusText = t('order.partial');
            statusClass = 'status-pending';
        } else {
            statusText = t('order.pending');
            statusClass = 'status-pending';
        }
        const items = o.items.map(i => `${i.quantity}× ${i.product_name}`).join(', ');
        const time = new Date(o.created_at).toLocaleTimeString();
        return `<div style="padding:8px 0; border-bottom:1px solid #eee;">
            <span class="${statusClass}" style="font-size:16px;">${statusText}</span>
            <span style="margin-left:8px;">${items}</span>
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

async function checkSession() {
    const resp = await fetch('/api/sessions/current');
    if (resp.ok) {
        document.getElementById('no-session-dash').style.display = 'none';
        document.getElementById('dash-content').style.display = '';
        loadAll();
    } else {
        document.getElementById('no-session-dash').style.display = '';
        document.getElementById('dash-content').style.display = 'none';
    }
}

function loadAll() { loadOrders(); loadStock(); }

const evtSource = new EventSource('/api/stream');
evtSource.addEventListener('new_order', loadAll);
evtSource.addEventListener('item_served', loadAll);
evtSource.addEventListener('item_unserved', loadAll);
evtSource.addEventListener('stock_update', loadAll);
evtSource.addEventListener('session_changed', checkSession);

checkSession();
