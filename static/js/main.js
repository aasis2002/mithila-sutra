/**
 * ==============================================================================
 * WearWell — Interactive Client JavaScript (Nepali Market Edition)
 * ==============================================================================
 * Vanilla ES6+ without heavy third-party dependencies.
 * Implements WCAG 2.2 AA keyboard navigation, focus trapping, dark theme persistence,
 * live debounced search, sticky mobile action bar observer, and accessible gallery.
 */

document.addEventListener('DOMContentLoaded', () => {
  initThemeToggle();
  initAccessibleMobileDrawer();
  initSearchModal();
  initProductGallery();
  initStickyMobileBar();
  initToastAlerts();
  initCopyButtons();
  initHeaderScroll();
});

/* ----------------------------------------------------------------------------
 * 1. Dark Mode Theme Switcher (LocalStorage + System Preference)
 * ---------------------------------------------------------------------------- */
function initThemeToggle() {
  const themeToggles = document.querySelectorAll('.theme-toggle-btn');
  const savedTheme = localStorage.getItem('wearwell-theme');
  const prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  
  // Set initial theme
  const initialTheme = savedTheme || (prefersDark ? 'dark' : 'light');
  applyTheme(initialTheme);

  themeToggles.forEach(btn => {
    btn.addEventListener('click', () => {
      const current = document.documentElement.getAttribute('data-theme') || (document.documentElement.classList.contains('dark') ? 'dark' : 'light');
      const next = current === 'dark' ? 'light' : 'dark';
      applyTheme(next);
      localStorage.setItem('wearwell-theme', next);
    });
  });

  // Listen to OS theme changes if user hasn't explicitly set a preference
  if (window.matchMedia) {
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => {
      if (!localStorage.getItem('wearwell-theme')) {
        applyTheme(e.matches ? 'dark' : 'light');
      }
    });
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    if (theme === 'dark') {
      document.documentElement.classList.add('dark');
      document.documentElement.classList.remove('light');
    } else {
      document.documentElement.classList.remove('dark');
      document.documentElement.classList.add('light');
    }
    themeToggles.forEach(btn => {
      btn.setAttribute('aria-pressed', theme === 'dark');
      btn.setAttribute('aria-label', `Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`);
    });
  }
}

/* ----------------------------------------------------------------------------
 * 2. Mobile Navigation Drawer with Focus Trapping & ARIA Management
 * ---------------------------------------------------------------------------- */
function initAccessibleMobileDrawer() {
  const toggleBtn = document.getElementById('mobile-menu-toggle');
  const closeBtn = document.getElementById('mobile-menu-close');
  const drawer = document.getElementById('mobile-menu-drawer');
  const backdrop = document.getElementById('mobile-menu-backdrop');

  if (!toggleBtn || !drawer) return;

  let previousActiveElement = null;

  function openDrawer() {
    previousActiveElement = document.activeElement;
    drawer.classList.remove('translate-x-full');
    if (backdrop) backdrop.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
    toggleBtn.setAttribute('aria-expanded', 'true');

    // Focus first focusable element inside drawer
    const focusables = getFocusables(drawer);
    if (focusables.length > 0) {
      setTimeout(() => focusables[0].focus(), 100);
    }
  }

  function closeDrawer() {
    drawer.classList.add('translate-x-full');
    if (backdrop) backdrop.classList.add('hidden');
    document.body.style.overflow = '';
    toggleBtn.setAttribute('aria-expanded', 'false');

    if (previousActiveElement && typeof previousActiveElement.focus === 'function') {
      previousActiveElement.focus();
    }
  }

  toggleBtn.addEventListener('click', openDrawer);
  if (closeBtn) closeBtn.addEventListener('click', closeDrawer);
  if (backdrop) backdrop.addEventListener('click', closeDrawer);

  // Keyboard navigation: Escape key & Focus trapping
  window.addEventListener('keydown', (e) => {
    if (drawer.classList.contains('translate-x-full')) return;

    if (e.key === 'Escape') {
      e.preventDefault();
      closeDrawer();
      return;
    }

    if (e.key === 'Tab') {
      const focusables = getFocusables(drawer);
      if (focusables.length === 0) return;

      const firstEl = focusables[0];
      const lastEl = focusables[focusables.length - 1];

      if (e.shiftKey && document.activeElement === firstEl) {
        e.preventDefault();
        lastEl.focus();
      } else if (!e.shiftKey && document.activeElement === lastEl) {
        e.preventDefault();
        firstEl.focus();
      }
    }
  });
}

/* ----------------------------------------------------------------------------
 * 3. Live Search Modal with Debounce & Keyboard Shortcut (Ctrl+K / Cmd+K)
 * ---------------------------------------------------------------------------- */
function initSearchModal() {
  const searchModal = document.getElementById('search-modal');
  const openButtons = document.querySelectorAll('.open-search-modal');
  const closeBtn = document.getElementById('close-search-modal');
  const searchInput = document.getElementById('modal-search-input');
  const suggestionsBox = document.getElementById('search-suggestions');
  const searchLoading = document.getElementById('search-loading');

  if (!searchModal) return;

  let lastActive = null;

  function openSearch() {
    lastActive = document.activeElement;
    searchModal.classList.remove('hidden');
    searchModal.classList.add('flex');
    searchModal.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';

    if (searchInput) {
      setTimeout(() => searchInput.focus(), 80);
    }
  }

  function closeSearch() {
    searchModal.classList.add('hidden');
    searchModal.classList.remove('flex');
    searchModal.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';

    if (searchInput) searchInput.value = '';
    if (suggestionsBox) suggestionsBox.innerHTML = '';
    if (lastActive && typeof lastActive.focus === 'function') {
      lastActive.focus();
    }
  }

  openButtons.forEach(btn => btn.addEventListener('click', openSearch));
  if (closeBtn) closeBtn.addEventListener('click', closeSearch);

  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !searchModal.classList.contains('hidden')) {
      e.preventDefault();
      closeSearch();
    }
    // Ctrl+K or Cmd+K shortcut
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      openSearch();
    }
  });

  searchModal.addEventListener('click', (e) => {
    if (e.target === searchModal) closeSearch();
  });

  // Debounced Live Suggestions Fetcher
  let debounceTimer = null;
  if (searchInput && suggestionsBox) {
    searchInput.addEventListener('input', () => {
      clearTimeout(debounceTimer);
      const query = searchInput.value.trim();

      if (query.length < 2) {
        suggestionsBox.innerHTML = '';
        if (searchLoading) searchLoading.classList.add('hidden');
        return;
      }

      if (searchLoading) searchLoading.classList.remove('hidden');

      debounceTimer = setTimeout(() => {
        fetch(`/api/search-suggestions/?q=${encodeURIComponent(query)}`)
          .then(res => res.json())
          .then(data => {
            if (searchLoading) searchLoading.classList.add('hidden');
            if (!data.results || data.results.length === 0) {
              suggestionsBox.innerHTML = `
                <div class="p-4 text-center text-xs text-slate-500">
                  No products found for "<span class="font-semibold text-slate-700">${escapeHtml(query)}</span>"
                </div>`;
              return;
            }

            suggestionsBox.innerHTML = data.results.map(item => `
              <a href="${item.url}" class="flex items-center gap-3.5 p-3 rounded-xl hover:bg-stone-100 dark:hover:bg-[#18181D] transition-colors group">
                <div class="w-12 h-14 rounded-lg bg-stone-100 dark:bg-[#16161B] border border-stone-200 dark:border-[#222228] overflow-hidden flex-shrink-0">
                  ${item.image ? `<img src="${item.image}" alt="${escapeHtml(item.name)}" class="w-full h-full object-cover" loading="lazy" decoding="async">` : '<div class="w-full h-full flex items-center justify-center text-[10px] text-stone-400">No img</div>'}
                </div>
                <div class="flex-1 min-w-0">
                  <span class="text-[10px] uppercase font-bold tracking-wider text-[#8F6E20] dark:text-[#D4AF37]">${escapeHtml(item.category)}</span>
                  <p class="text-xs font-semibold text-slate-900 dark:text-slate-100 truncate group-hover:text-[#8F6E20] dark:group-hover:text-[#D4AF37] transition-colors">${escapeHtml(item.name)}</p>
                  <p class="text-xs font-bold text-[#8F6E20] dark:text-[#D4AF37] font-mono">${item.price}</p>
                </div>
                <span class="text-xs text-stone-400 group-hover:text-[#8F6E20] dark:group-hover:text-[#D4AF37] transition-colors">&rarr;</span>
              </a>
            `).join('');
          })
          .catch(() => {
            if (searchLoading) searchLoading.classList.add('hidden');
          });
      }, 200);
    });
  }
}

/* ----------------------------------------------------------------------------
 * 4. Product Gallery Thumbnail Switcher with Keyboard Navigation
 * ---------------------------------------------------------------------------- */
function initProductGallery() {
  const mainImage = document.getElementById('gallery-main-image');
  const thumbnails = document.querySelectorAll('.gallery-thumb');

  if (!mainImage || thumbnails.length === 0) return;

  thumbnails.forEach(thumb => {
    function selectThumb() {
      const fullSrc = thumb.getAttribute('data-full-image');
      const altText = thumb.getAttribute('data-alt');

      if (fullSrc) {
        mainImage.style.opacity = '0.4';
        setTimeout(() => {
          mainImage.src = fullSrc;
          if (altText) mainImage.alt = altText;
          mainImage.style.opacity = '1';
        }, 120);

        thumbnails.forEach(t => {
          t.setAttribute('aria-selected', 'false');
          t.classList.remove('border-[#D4AF37]', 'ring-2', 'ring-[#D4AF37]');
          t.classList.add('border-transparent');
        });

        thumb.setAttribute('aria-selected', 'true');
        thumb.classList.remove('border-transparent');
        thumb.classList.add('border-[#D4AF37]', 'ring-2', 'ring-[#D4AF37]');
      }
    }

    thumb.addEventListener('click', selectThumb);
    thumb.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        selectThumb();
      }
    });
  });
}

/* ----------------------------------------------------------------------------
 * 5. Sticky Mobile Action Bar Observer (Conversion Optimization)
 * ---------------------------------------------------------------------------- */
function initStickyMobileBar() {
  const primaryCTA = document.getElementById('primary-inquire-btn');
  const stickyBar = document.getElementById('sticky-mobile-bar');

  if (!primaryCTA || !stickyBar) return;

  const observer = new IntersectionObserver(([entry]) => {
    // Show sticky bottom bar only when primary CTA has scrolled out of view
    if (!entry.isIntersecting && entry.boundingClientRect.top < 0) {
      stickyBar.classList.add('is-visible');
    } else {
      stickyBar.classList.remove('is-visible');
    }
  }, { threshold: 0.1 });

  observer.observe(primaryCTA);
}

/* ----------------------------------------------------------------------------
 * 6. Accessible Toast Notifications with ARIA Live Region
 * ---------------------------------------------------------------------------- */
function initToastAlerts() {
  const toasts = document.querySelectorAll('.toast-alert');
  toasts.forEach(toast => {
    const closeBtn = toast.querySelector('.toast-close');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => {
        dismissToast(toast);
      });
    }
    // Auto dismiss after 5.5s
    setTimeout(() => {
      dismissToast(toast);
    }, 5500);
  });

  function dismissToast(el) {
    if (el && el.parentElement) {
      el.style.opacity = '0';
      el.style.transform = 'translateY(-10px)';
      el.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
      setTimeout(() => el.remove(), 320);
    }
  }
}

/* ----------------------------------------------------------------------------
 * 7. Copy Link Button with Live Tooltip
 * ---------------------------------------------------------------------------- */
function initCopyButtons() {
  const copyBtns = document.querySelectorAll('.copy-link-btn');
  copyBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const url = btn.getAttribute('data-copy-url') || window.location.href;
      navigator.clipboard.writeText(url).then(() => {
        const originalHTML = btn.innerHTML;
        btn.innerHTML = `
          <svg class="w-4 h-4 text-emerald-600 inline mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg>
          <span>Link Copied!</span>
        `;
        setTimeout(() => {
          btn.innerHTML = originalHTML;
        }, 2500);
      });
    });
  });
}

/* ----------------------------------------------------------------------------
 * 8. Dynamic Luxury Header Scroll Behavior
 * ---------------------------------------------------------------------------- */
function initHeaderScroll() {
  const header = document.getElementById('main-header');
  if (!header) return;

  let ticking = false;

  function updateHeader() {
    if (window.scrollY > 15) {
      header.classList.add('is-scrolled');
    } else {
      header.classList.remove('is-scrolled');
    }
    ticking = false;
  }

  window.addEventListener('scroll', () => {
    if (!ticking) {
      window.requestAnimationFrame(updateHeader);
      ticking = true;
    }
  }, { passive: true });

  updateHeader();
}

/* ----------------------------------------------------------------------------
 * Helper Utilities
 * ---------------------------------------------------------------------------- */
function getFocusables(container) {
  return Array.from(container.querySelectorAll(
    'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
  ));
}

function escapeHtml(str) {
  const p = document.createElement('p');
  p.textContent = str;
  return p.innerHTML;
}
