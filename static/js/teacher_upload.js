/* Mejora progresiva: muestra el nombre del DOCX seleccionado sin subirlo ni leer su contenido. */
document.addEventListener('DOMContentLoaded', () => {
  const input = document.querySelector('.teacher-import input[type="file"]');
  const label = document.getElementById('teacher-selected-file');
  if (!input || !label) return;
  input.addEventListener('change', () => {
    const selected = input.files && input.files.length ? input.files[0] : null;
    label.textContent = selected ? selected.name : 'Ningún archivo seleccionado';
  });
});
