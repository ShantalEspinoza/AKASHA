/* Visibilidad local del campo; nunca lee ni guarda la contraseña. */
(function () {
  'use strict';
  const password = document.getElementById('id_password');
  const button = document.getElementById('toggle-password');
  const warning = document.getElementById('auth-caps-warning');
  if (!password || !button) return;
  button.disabled = false;
  button.addEventListener('click', function () {
    const visible = password.type === 'password';
    password.type = visible ? 'text' : 'password';
    button.setAttribute('aria-pressed', String(visible));
    button.setAttribute('aria-label', visible ? 'Ocultar contraseña' : 'Mostrar contraseña');
    button.classList.toggle('is-visible', visible);
    const label = button.querySelector('.auth-reveal-label');
    if (label) label.textContent = visible ? 'Ocultar' : 'Mostrar';
    password.focus({ preventScroll: true });
  });
  if (warning) {
    function updateCaps(event) {
      if (typeof event.getModifierState === 'function') {
        warning.hidden = !event.getModifierState('CapsLock');
      }
    }
    password.addEventListener('keydown', updateCaps);
    password.addEventListener('keyup', updateCaps);
    password.addEventListener('blur', function () { warning.hidden = true; });
  }
})();
