let products = [];
let editingId = null;

function formatCents(c) { return c != null ? (c / 100).toFixed(2) + ' €' : '—'; }

// === Session management ===

async function loadSession() {
    const section = document.getElementById('session-section');
    const resp = await fetch('/api/sessions/current');
    if (resp.ok) {
        const s = await resp.json();
        const summResp = await fetch(`/api/sessions/${s.id}/summary`);
        const summ = await summResp.json();
        section.innerHTML = `
            <p><strong>${t('session.open')}</strong> — ${new Date(s.opened_at).toLocaleString()}</p>
            <div class="summary-grid" style="margin:var(--gap) 0;">
                <div class="summary-stat"><div class="label">${t('session.total_orders')}</div><div class="value">${summ.total_orders}</div></div>
                <div class="summary-stat"><div class="label">${t('session.fully_served')}</div><div class="value">${summ.fully_served}</div></div>
                <div class="summary-stat"><div class="label">${t('session.revenue')}</div><div class="value">${formatCents(summ.revenue)}</div></div>
                <div class="summary-stat"><div class="label">${t('session.profit')}</div><div class="value">${formatCents(summ.profit)}</div></div>
            </div>
            <button class="btn btn-danger" onclick="closeSession(${s.id})">${t('session.close')}</button>
        `;
    } else {
        section.innerHTML = `
            <p>${t('session.no_session')}</p>
            <button class="btn btn-primary" onclick="startSession()">${t('session.open')}</button>
        `;
    }
}

async function startSession() {
    await fetch('/api/sessions', { method: 'POST' });
    loadSession();
}

async function closeSession(id) {
    await fetch(`/api/sessions/${id}/close`, { method: 'PUT' });
    loadSession();
    loadHistory();
}

async function reopenSession(id) {
    await fetch(`/api/sessions/${id}/reopen`, { method: 'PUT' });
    loadSession();
    loadHistory();
}

async function loadHistory() {
    const resp = await fetch('/api/sessions');
    const sessions = await resp.json();
    const container = document.getElementById('session-history');

    if (sessions.length === 0) {
        container.innerHTML = '';
        return;
    }

    let html = '';
    for (const s of sessions) {
        if (s.status === 'open') continue;
        const summResp = await fetch(`/api/sessions/${s.id}/summary`);
        const summ = await summResp.json();
        html += `<div class="session-card">
            <h3>${new Date(s.opened_at).toLocaleDateString()} — ${t('session.closed')}</h3>
            <div class="summary-grid">
                <div class="summary-stat"><div class="label">${t('session.total_orders')}</div><div class="value">${summ.total_orders}</div></div>
                <div class="summary-stat"><div class="label">${t('session.fully_served')}</div><div class="value">${summ.fully_served}</div></div>
                <div class="summary-stat"><div class="label">${t('session.revenue')}</div><div class="value">${formatCents(summ.revenue)}</div></div>
                <div class="summary-stat"><div class="label">${t('session.profit')}</div><div class="value">${formatCents(summ.profit)}</div></div>
            </div>
            ${s.id === sessions[0].id ? `<button class="btn btn-secondary" style="margin-top:8px;" onclick="reopenSession(${s.id})">${t('session.reopen')}</button>` : ''}
        </div>`;
    }
    container.innerHTML = html;
}

// === Product management ===

async function loadProducts() {
    const resp = await fetch('/api/products');
    products = await resp.json();
    renderTable();
}

function renderTable() {
    const tbody = document.getElementById('product-table');
    tbody.innerHTML = products.map(p => `
        <tr>
            <td>${p.name}</td>
            <td>${formatCents(p.sale_price)}</td>
            <td>${p.unlimited ? '∞' : p.stock}</td>
            <td>
                <button class="btn btn-secondary" onclick="editProduct(${p.id})">${t('product.edit')}</button>
                <button class="btn btn-danger" onclick="deleteProduct(${p.id})">${t('product.delete')}</button>
            </td>
        </tr>
    `).join('');
}

function showAddForm() {
    editingId = null;
    document.getElementById('pf-name').value = '';
    document.getElementById('pf-sale-price').value = '';
    document.getElementById('pf-cost-price').value = '';
    document.getElementById('pf-stock').value = '0';
    document.getElementById('pf-unlimited').checked = false;
    document.getElementById('product-form').style.display = 'block';
    document.getElementById('btn-add').style.display = 'none';
}

function editProduct(id) {
    const p = products.find(x => x.id === id);
    editingId = id;
    document.getElementById('pf-name').value = p.name;
    document.getElementById('pf-sale-price').value = p.sale_price ?? '';
    document.getElementById('pf-cost-price').value = p.cost_price ?? '';
    document.getElementById('pf-stock').value = p.stock;
    document.getElementById('pf-unlimited').checked = p.unlimited;
    document.getElementById('product-form').style.display = 'block';
    document.getElementById('btn-add').style.display = 'none';
}

function cancelEdit() {
    document.getElementById('product-form').style.display = 'none';
    document.getElementById('btn-add').style.display = '';
    editingId = null;
}

async function saveProduct() {
    const body = {
        name: document.getElementById('pf-name').value,
        sale_price: parseInt(document.getElementById('pf-sale-price').value) || null,
        cost_price: parseInt(document.getElementById('pf-cost-price').value) || null,
        stock: parseInt(document.getElementById('pf-stock').value) || 0,
        unlimited: document.getElementById('pf-unlimited').checked,
    };
    if (editingId) {
        await fetch(`/api/products/${editingId}`, { method: 'PUT', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body) });
    } else {
        await fetch('/api/products', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body) });
    }
    cancelEdit();
    loadProducts();
}

async function deleteProduct(id) {
    if (!confirm(t('confirm.delete'))) return;
    await fetch(`/api/products/${id}`, { method: 'DELETE' });
    loadProducts();
}

// SSE
const evtSource = new EventSource('/api/stream');
evtSource.addEventListener('stock_update', () => loadProducts());
evtSource.addEventListener('new_order', () => loadSession());
evtSource.addEventListener('item_served', () => loadSession());
evtSource.addEventListener('item_unserved', () => loadSession());
evtSource.addEventListener('session_changed', () => { loadSession(); loadHistory(); });

// === Settings ===

async function loadSettings() {
    const resp = await fetch('/api/settings');
    const settings = await resp.json();
    document.getElementById('ticket-title').value = settings.ticket_title || '';
}

async function saveTicketTitle() {
    const value = document.getElementById('ticket-title').value;
    await fetch('/api/settings', {
        method: 'PUT',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ticket_title: value}),
    });
}

loadSettings();
loadProducts();
loadSession();
loadHistory();
