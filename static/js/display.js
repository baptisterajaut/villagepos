const qrContainer = document.getElementById('qr-code');
const qrUuid = document.getElementById('qr-uuid');
const qrWaiting = document.getElementById('qr-waiting');
const qrItems = document.getElementById('qr-items');

async function showOrder(uuid) {
    qrWaiting.style.display = 'none';
    const resp = await fetch(`/api/orders/${uuid}`);
    if (!resp.ok) return;
    const order = await resp.json();

    qrItems.innerHTML = order.items
        .map(i => `${i.quantity}× ${i.product_name}`)
        .join('<br>');

    qrContainer.innerHTML = '';
    QRCode.toCanvas(uuid, { width: 400, margin: 2 }, (err, canvas) => {
        if (!err) qrContainer.appendChild(canvas);
    });
    qrUuid.textContent = uuid;
}

const evtSource = new EventSource('/api/stream');
evtSource.addEventListener('new_order', (e) => {
    const data = JSON.parse(e.data);
    showOrder(data.uuid);
});
