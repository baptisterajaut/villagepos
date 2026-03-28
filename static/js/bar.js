const video = document.getElementById('video');
const canvas = document.getElementById('scan-canvas');
const ctx = canvas.getContext('2d', { willReadFrequently: true });
let scanning = true;
let currentOrder = null;
let serveHistory = []; // stack of item_id for undo
let wasFullyServedOnScan = false;

async function startCamera() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: 'environment' }
        });
        video.srcObject = stream;
        video.play();
        requestAnimationFrame(scanFrame);
    } catch (e) {
        // Camera unavailable (no HTTPS, no permission, no device)
        video.parentElement.style.display = 'none';
    }
}

function manualLookup() {
    const input = document.getElementById('manual-uuid');
    const uuid = input.value.trim();
    if (uuid) {
        input.value = '';
        loadOrder(uuid);
    }
}

function scanFrame() {
    if (!scanning) return;
    if (video.readyState === video.HAVE_ENOUGH_DATA) {
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        ctx.drawImage(video, 0, 0);
        const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
        const code = jsQR(imageData.data, canvas.width, canvas.height);
        if (code && code.data) {
            loadOrder(code.data);
            return;
        }
    }
    requestAnimationFrame(scanFrame);
}

async function loadOrder(uuid) {
    scanning = false;
    const resp = await fetch(`/api/orders/${uuid}`);
    if (!resp.ok) {
        alert('Order not found');
        backToScanner();
        return;
    }
    currentOrder = await resp.json();
    serveHistory = [];
    wasFullyServedOnScan = currentOrder.is_fully_served;

    fetch('/api/bar-log', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ order_uuid: uuid, action: 'scanned' }),
    });

    renderOrder();
}

function renderOrder() {
    document.getElementById('scanner-section').style.display = 'none';
    document.getElementById('order-section').style.display = '';

    const statusEl = document.getElementById('served-status');
    const buttonsEl = document.getElementById('serve-buttons');
    const undoBtn = document.getElementById('btn-bar-undo');

    if (wasFullyServedOnScan) {
        statusEl.innerHTML = `<div class="status-served">${t('order.already_served')}</div>`;
        buttonsEl.innerHTML = '';
        undoBtn.disabled = true;
        return;
    }

    statusEl.innerHTML = '';
    undoBtn.disabled = serveHistory.length === 0;

    buttonsEl.innerHTML = currentOrder.items.map(item => {
        const done = item.served >= item.quantity;
        return `<div class="serve-btn ${done ? 'served' : ''}"
                     onclick="${done ? '' : `serveItem(${item.id})`}">
            <span>${item.product_name}</span>
            <span class="serve-count">${item.served}/${item.quantity}</span>
        </div>`;
    }).join('');
}

async function serveItem(itemId) {
    const resp = await fetch(`/api/orders/${currentOrder.uuid}/serve-item`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ order_item_id: itemId }),
    });
    if (resp.ok) {
        currentOrder = await resp.json();
        serveHistory.push(itemId);
        renderOrder();
    }
}

async function undoLastServe() {
    if (serveHistory.length === 0) return;
    const itemId = serveHistory.pop();
    const resp = await fetch(`/api/orders/${currentOrder.uuid}/unserve-item`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ order_item_id: itemId }),
    });
    if (resp.ok) {
        currentOrder = await resp.json();
        renderOrder();
    }
}

async function confirmAndBack() {
    if (currentOrder) {
        await fetch('/api/bar-log', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ order_uuid: currentOrder.uuid, action: 'confirmed' }),
        });
    }
    backToScanner();
}

function backToScanner() {
    document.getElementById('scanner-section').style.display = '';
    document.getElementById('order-section').style.display = 'none';
    currentOrder = null;
    serveHistory = [];
    scanning = true;
    requestAnimationFrame(scanFrame);
}

startCamera();
