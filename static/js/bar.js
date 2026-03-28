const video = document.getElementById('video');
const canvas = document.getElementById('scan-canvas');
const ctx = canvas.getContext('2d', { willReadFrequently: true });
let scanning = true;

async function startCamera() {
    const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment' }
    });
    video.srcObject = stream;
    video.play();
    requestAnimationFrame(scanFrame);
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
    const order = await resp.json();
    renderOrder(order);
}

function renderOrder(order) {
    document.getElementById('scanner-section').style.display = 'none';
    document.getElementById('order-section').style.display = 'block';

    const isServed = order.status === 'served';
    const statusClass = isServed ? 'status-served' : 'status-pending';
    const statusText = isServed ? t('order.already_served') : t('order.pending');

    const itemsHtml = order.items.map(i =>
        `<div class="cart-item"><span>${i.product_name}</span><span>× ${i.quantity}</span></div>`
    ).join('');

    document.getElementById('order-detail').innerHTML = `
        <p class="${statusClass}">${statusText}</p>
        <div style="margin:1rem 0;">${itemsHtml}</div>
        ${isServed ? '' : `<button class="btn btn-primary" onclick="serveOrder('${order.uuid}')">${t('order.mark_served')}</button>`}
    `;
}

async function serveOrder(uuid) {
    const resp = await fetch(`/api/orders/${uuid}/serve`, { method: 'PUT' });
    if (resp.ok) {
        const order = await resp.json();
        renderOrder(order);
    }
}

function backToScanner() {
    document.getElementById('scanner-section').style.display = '';
    document.getElementById('order-section').style.display = 'none';
    scanning = true;
    requestAnimationFrame(scanFrame);
}

startCamera();
