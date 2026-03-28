const qrContainer = document.getElementById('qr-code');
const qrUuid = document.getElementById('qr-uuid');
const qrWaiting = document.getElementById('qr-waiting');

function showQR(uuid) {
    qrWaiting.style.display = 'none';
    qrContainer.innerHTML = '';
    QRCode.toCanvas(uuid, { width: 400, margin: 2 }, (err, canvas) => {
        if (!err) qrContainer.appendChild(canvas);
    });
    qrUuid.textContent = uuid;
}

const evtSource = new EventSource('/api/stream');
evtSource.addEventListener('new_order', (e) => {
    const data = JSON.parse(e.data);
    showQR(data.uuid);
});
