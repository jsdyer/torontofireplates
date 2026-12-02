import { splitState } from './model.mjs';

const board = document.querySelector('#map');
if (board) {
  const slider = document.querySelector('#reveal');
  const zoom = document.querySelector('#zoom');
  const position = document.querySelector('#position');
  const positionField = document.querySelector('#position-field');
  const buttons = Array.from(document.querySelectorAll('[data-split]'));

  function renderSplit(value) {
    const view = splitState(value);
    slider.value = String(view.early);
    slider.setAttribute('aria-valuetext', view.description);
    board.style.setProperty('--split', view.early + '%');
    board.classList.toggle('early-only', view.late === 0);
    board.classList.toggle('late-only', view.early === 0);
    for (const button of buttons) {
      const preset = Number(button.dataset.split);
      const selected = preset === 50 ? view.early > 0 && view.late > 0 : preset === view.early;
      button.setAttribute('aria-pressed', String(selected));
    }
  }

  function renderZoom() {
    const [x, y] = position.value.split(',');
    board.style.setProperty('--zoom', zoom.value);
    board.style.setProperty('--origin', x + '% ' + y + '%');
    positionField.hidden = zoom.value === '1';
  }

  for (const button of buttons) {
    button.addEventListener('click', () => renderSplit(button.dataset.split));
  }
  slider.addEventListener('input', () => renderSplit(slider.value));
  zoom.addEventListener('change', renderZoom);
  position.addEventListener('change', renderZoom);
  renderSplit(slider.value);
  renderZoom();
  slider.hidden = false;
  document.querySelector('#controls').hidden = false;
  board.classList.add('interactive');
}
