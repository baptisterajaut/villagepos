let products = [];
let editingId = null;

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
            <td>${p.price != null ? p.price.toFixed(2) + '€' : '—'}</td>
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
    document.getElementById('pf-price').value = '';
    document.getElementById('pf-stock').value = '0';
    document.getElementById('pf-unlimited').checked = false;
    document.getElementById('product-form').style.display = 'block';
    document.getElementById('btn-add').style.display = 'none';
}

function editProduct(id) {
    const p = products.find(x => x.id === id);
    editingId = id;
    document.getElementById('pf-name').value = p.name;
    document.getElementById('pf-price').value = p.price ?? '';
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
        price: parseFloat(document.getElementById('pf-price').value) || null,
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

// SSE for real-time stock updates
const evtSource = new EventSource('/api/stream');
evtSource.addEventListener('stock_update', () => loadProducts());

loadProducts();
