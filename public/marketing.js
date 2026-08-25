document.querySelector('#demo-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const message = document.querySelector('#form-message');
  const payload = Object.fromEntries(new FormData(form));
  payload.locations = Number(payload.locations);
  payload.cameras = Number(payload.cameras);
  message.textContent = 'Sending…';
  try {
    const response = await fetch('/api/demo/request', {
      method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Could not submit request.');
    message.textContent = 'Thank you — your demo request has been received.';
    form.reset();
  } catch (error) {
    message.textContent = error.message;
  }
});

