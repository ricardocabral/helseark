const navigation = document.querySelector('nav');
const menu = document.querySelector('.menu');

function setMenu(open) {
  menu.setAttribute('aria-expanded', String(open));
  navigation.classList.toggle('open', open);
  if (open) navigation.querySelector('a').focus();
}

menu.addEventListener('click', () => setMenu(!navigation.classList.contains('open')));
document.addEventListener('click', event => {
  if (!menu.contains(event.target)) setMenu(false);
});
document.addEventListener('focusin', event => {
  if (!event.target.closest('header')) setMenu(false);
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && navigation.classList.contains('open')) {
    setMenu(false);
    menu.focus();
  }
});

// Keep the invented checkup's FHIR decimal tokens intact, including trailing zeros.
const examples = {
  albumin: [9, '24-hour urine albumin: ', '{"value":3.00,"comparator":"<","unit":"mg/24 h"}'],
  neutrophils: [7, 'Neutrophils (%) ', '{"value":54.0,"unit":"%"}'],
  total: [13, 'Total cholesterol ', '{"value":196.00,"unit":"mg/dL"}'],
  hdl: [13, 'HDL cholesterol ', '{"value":54.00,"unit":"mg/dL"}'],
};

function showExample(input) {
  const [line, quote, quantity] = examples[input.value];
  const mark = document.createElement('mark');
  mark.textContent = input.labels[0].querySelector('code').textContent;
  document.querySelector('blockquote').replaceChildren(quote, mark);
  document.getElementById('line').textContent = line;
  document.getElementById('source').hash = 'L' + line;
  document.getElementById('quantity').textContent = quantity;
}

document.querySelector('fieldset').addEventListener('change', event => showExample(event.target));
window.addEventListener('pageshow', () => showExample(document.querySelector('input:checked')));

const copy = document.querySelector('.copy');
const feedback = copy.querySelector('span');
const original = feedback.textContent;
const pt = document.documentElement.lang === 'pt-BR';
let reset;

copy.addEventListener('click', async () => {
  const code = document.getElementById('command');
  try {
    await navigator.clipboard.writeText(code.textContent);
    feedback.textContent = pt ? 'Copiado' : 'Copied';
  } catch {
    const range = document.createRange();
    range.selectNodeContents(code);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    feedback.textContent = pt ? 'Texto selecionado' : 'Text selected';
  }
  clearTimeout(reset);
  reset = setTimeout(() => { feedback.textContent = original; }, 2400);
});
