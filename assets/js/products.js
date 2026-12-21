/* All-products page: filter by category and by how much room the item takes in a $49-$75 order. */
(function () {
  'use strict';
  var items = document.querySelectorAll('.prod-item');
  if (!items.length) return;
  var empty = document.querySelector('.prod-empty');
  var state = { cat: 'all', band: 'all' };

  function apply() {
    var shown = 0;
    items.forEach(function (it) {
      var ok = (state.cat === 'all' || it.getAttribute('data-cat') === state.cat) &&
               (state.band === 'all' || it.getAttribute('data-band') === state.band);
      it.style.display = ok ? '' : 'none';
      if (ok) shown++;
    });
    if (empty) empty.hidden = shown > 0;
  }
  function select(kind, value) {
    document.querySelectorAll('.prod-filters [data-' + kind + ']').forEach(function (c) {
      c.classList.toggle('is-active', c.getAttribute('data-' + kind) === value);
    });
    state[kind] = value;
    apply();
  }
  document.querySelectorAll('.prod-filters .chip').forEach(function (chip) {
    chip.addEventListener('click', function () {
      if (chip.hasAttribute('data-cat')) select('cat', chip.getAttribute('data-cat'));
      else select('band', chip.getAttribute('data-band'));
    });
  });
  // products.html#small opens with the small "top-up" items selected (linked from the order splitter).
  if (location.hash === '#small') select('band', 'small');
})();
