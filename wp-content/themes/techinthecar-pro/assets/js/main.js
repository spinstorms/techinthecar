(function () {
  'use strict';

  function toggle(btn, panel, onOpen) {
    if (!btn || !panel) return;
    btn.addEventListener('click', function () {
      var open = panel.classList.toggle('is-open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (open && onOpen) onOpen();
    });
  }

  var menuBtn = document.getElementById('menu-toggle');
  var nav = document.getElementById('site-menu');
  var searchBtn = document.getElementById('search-toggle');
  var searchBar = document.getElementById('site-search-bar');

  toggle(menuBtn, nav);
  toggle(searchBtn, searchBar, function () {
    var input = searchBar.querySelector('input[type="search"]');
    if (input) input.focus();
  });

  // Close open panels with Escape.
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    [[menuBtn, nav], [searchBtn, searchBar]].forEach(function (pair) {
      if (pair[0] && pair[1] && pair[1].classList.contains('is-open')) {
        pair[1].classList.remove('is-open');
        pair[0].setAttribute('aria-expanded', 'false');
        pair[0].focus();
      }
    });
  });

  // Click-to-play YouTube facade.
  function activateFacade(el) {
    var id = el.getAttribute('data-yt-id');
    if (!id || el.querySelector('iframe')) return;
    var iframe = document.createElement('iframe');
    iframe.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(id) + '?autoplay=1&rel=0';
    iframe.title = el.getAttribute('aria-label') || 'YouTube video';
    iframe.setAttribute('allow', 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture');
    iframe.setAttribute('allowfullscreen', '');
    el.innerHTML = '';
    el.appendChild(iframe);
  }

  document.addEventListener('click', function (e) {
    var facade = e.target.closest && e.target.closest('.titc-yt-facade');
    if (facade) activateFacade(facade);
  });

  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    var facade = e.target.closest && e.target.closest('.titc-yt-facade');
    if (facade) {
      e.preventDefault();
      activateFacade(facade);
    }
  });
})();
