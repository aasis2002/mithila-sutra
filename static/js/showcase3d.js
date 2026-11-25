/**
 * ==============================================================================
 * Mithila Sutra — Lightweight 3D Visuals, GSAP ScrollTrigger & Lightbox Engine
 * ==============================================================================
 * Respects prefers-reduced-motion, pauses offscreen rendering for mobile battery,
 * and enhances product cards with subtle 3D perspective tilt.
 */

(function () {
  const prefersReducedMotion =
    window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  document.addEventListener('DOMContentLoaded', () => {
    initTransparentNavbar();
    initLuxuryLightbox();
    initWhatsAppClickTracking();

    if (!prefersReducedMotion) {
      initHeroThreeParticles();
      initGsapShowcaseAnimations();
      init3DCardTilt();
    } else {
      document.querySelectorAll('[data-reveal], [data-hero-animate]').forEach((el) => {
        el.style.opacity = '1';
        el.style.transform = 'none';
      });
    }
  });

  /* --------------------------------------------------------------------------
   * 1. Transparent-over-Hero Sticky Navbar Transition
   * -------------------------------------------------------------------------- */
  function initTransparentNavbar() {
    const header = document.getElementById('main-header');
    if (!header) return;

    const hasHeroOverlay = header.dataset.heroTransparent === 'true';

    function updateNav() {
      const scrolled = window.scrollY > 40;
      if (scrolled) {
        header.classList.add('is-scrolled');
      } else {
        header.classList.remove('is-scrolled');
      }
      if (!hasHeroOverlay) {
        header.classList.add('navbar-solid');
      }
    }

    updateNav();
    window.addEventListener('scroll', updateNav, { passive: true });
  }

  /* --------------------------------------------------------------------------
   * 2. Lightweight Three.js Ambient Gold Dust in Hero
   * -------------------------------------------------------------------------- */
  function initHeroThreeParticles() {
    const canvas = document.getElementById('hero-3d-canvas');
    if (!canvas || typeof THREE === 'undefined') return;

    const isMobile = window.innerWidth < 768;
    const particleCount = isMobile ? 36 : 72;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(
      55,
      canvas.clientWidth / Math.max(canvas.clientHeight, 1),
      0.1,
      100
    );
    camera.position.z = 18;

    const renderer = new THREE.WebGLRenderer({
      canvas: canvas,
      alpha: true,
      antialias: false,
      powerPreference: 'low-power',
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);

    // Champagne Gold particle geometry
    const geometry = new THREE.BufferGeometry();
    const positions = new Float32Array(particleCount * 3);
    const speeds = new Float32Array(particleCount);

    for (let i = 0; i < particleCount; i++) {
      positions[i * 3] = (Math.random() - 0.5) * 32;
      positions[i * 3 + 1] = (Math.random() - 0.5) * 18;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 10;
      speeds[i] = 0.004 + Math.random() * 0.008;
    }

    geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));

    const material = new THREE.PointsMaterial({
      color: 0xc6a15b,
      size: isMobile ? 0.14 : 0.17,
      transparent: true,
      opacity: 0.65,
      depthWrite: false,
    });

    const points = new THREE.Points(geometry, material);
    scene.add(points);

    let isVisible = true;
    let mouseX = 0;
    let mouseY = 0;

    if (!isMobile) {
      window.addEventListener(
        'mousemove',
        (e) => {
          mouseX = (e.clientX / window.innerWidth - 0.5) * 0.6;
          mouseY = (e.clientY / window.innerHeight - 0.5) * 0.4;
        },
        { passive: true }
      );
    }

    if ('IntersectionObserver' in window) {
      const obs = new IntersectionObserver(
        (entries) => {
          isVisible = entries[0].isIntersecting;
        },
        { threshold: 0.05 }
      );
      obs.observe(canvas);
    }

    window.addEventListener(
      'resize',
      () => {
        if (!canvas.parentElement) return;
        const w = canvas.parentElement.clientWidth;
        const h = canvas.parentElement.clientHeight;
        camera.aspect = w / Math.max(h, 1);
        camera.updateProjectionMatrix();
        renderer.setSize(w, h, false);
      },
      { passive: true }
    );

    function animate() {
      requestAnimationFrame(animate);
      if (!isVisible || document.hidden) return;

      const pos = geometry.attributes.position.array;
      for (let i = 0; i < particleCount; i++) {
        pos[i * 3 + 1] += speeds[i];
        if (pos[i * 3 + 1] > 9) {
          pos[i * 3 + 1] = -9;
        }
      }
      geometry.attributes.position.needsUpdate = true;

      points.rotation.y += (mouseX - points.rotation.y) * 0.03;
      points.rotation.x += (mouseY - points.rotation.x) * 0.03;

      renderer.render(scene, camera);
    }

    animate();
  }

  /* --------------------------------------------------------------------------
   * 3. GSAP + ScrollTrigger Luxury Reveals & Parallax
   * -------------------------------------------------------------------------- */
  function initGsapShowcaseAnimations() {
    if (typeof gsap === 'undefined') return;
    if (typeof ScrollTrigger !== 'undefined') {
      gsap.registerPlugin(ScrollTrigger);
    }

    // Hero entrance stagger
    const heroItems = document.querySelectorAll('[data-hero-animate]');
    if (heroItems.length) {
      gsap.fromTo(
        heroItems,
        { y: 28, opacity: 0 },
        {
          y: 0,
          opacity: 1,
          duration: 0.9,
          stagger: 0.12,
          ease: 'power3.out',
          clearProps: 'transform',
        }
      );
    }

    // Scroll reveals
    if (typeof ScrollTrigger !== 'undefined') {
      document.querySelectorAll('[data-reveal]').forEach((el) => {
        const delay = parseFloat(el.dataset.revealDelay || '0');
        gsap.fromTo(
          el,
          { y: 32, opacity: 0 },
          {
            y: 0,
            opacity: 1,
            duration: 0.85,
            delay: delay,
            ease: 'power2.out',
            clearProps: 'transform',
            scrollTrigger: {
              trigger: el,
              start: 'top 88%',
              once: true,
            },
          }
        );
      });

      // Subtle hero image parallax
      document.querySelectorAll('[data-parallax]').forEach((el) => {
        gsap.to(el, {
          yPercent: 10,
          ease: 'none',
          scrollTrigger: {
            trigger: el.closest('section') || el,
            start: 'top top',
            end: 'bottom top',
            scrub: true,
          },
        });
      });
    }
  }

  /* --------------------------------------------------------------------------
   * 4. Subtle 3D Perspective Tilt on Desktop Cards
   * -------------------------------------------------------------------------- */
  function init3DCardTilt() {
    const finePointer = window.matchMedia && window.matchMedia('(pointer: fine)').matches;
    if (!finePointer) return;

    document.querySelectorAll('[data-tilt]').forEach((card) => {
      card.addEventListener('mousemove', (e) => {
        const rect = card.getBoundingClientRect();
        const x = (e.clientX - rect.left) / rect.width - 0.5;
        const y = (e.clientY - rect.top) / rect.height - 0.5;
        const rotateX = (-y * 5).toFixed(2);
        const rotateY = (x * 5).toFixed(2);
        card.style.transform = `rotateX(${rotateX}deg) rotateY(${rotateY}deg) translateY(-4px)`;
      });

      card.addEventListener('mouseleave', () => {
        card.style.transform = '';
      });
    });
  }

  /* --------------------------------------------------------------------------
   * 5. Interactive Lightbox Viewer for Gallery & Product Showcase
   * -------------------------------------------------------------------------- */
  function initLuxuryLightbox() {
    const modal = document.getElementById('luxury-lightbox');
    const modalImg = document.getElementById('lightbox-image');
    const modalCaption = document.getElementById('lightbox-caption');
    const closeBtn = document.getElementById('lightbox-close');
    const prevBtn = document.getElementById('lightbox-prev');
    const nextBtn = document.getElementById('lightbox-next');

    const triggers = Array.from(document.querySelectorAll('[data-lightbox-src]'));
    if (!modal || !modalImg || triggers.length === 0) return;

    let currentIndex = 0;

    function showIndex(idx) {
      currentIndex = (idx + triggers.length) % triggers.length;
      const el = triggers[currentIndex];
      modalImg.src = el.dataset.lightboxSrc;
      modalImg.alt = el.dataset.lightboxTitle || 'Mithila Sutra Craftsmanship';
      if (modalCaption) {
        modalCaption.textContent = el.dataset.lightboxTitle || '';
      }
    }

    function openLightbox(idx) {
      showIndex(idx);
      modal.classList.remove('hidden');
      modal.classList.add('flex');
      document.body.style.overflow = 'hidden';
    }

    function closeLightbox() {
      modal.classList.add('hidden');
      modal.classList.remove('flex');
      document.body.style.overflow = '';
    }

    triggers.forEach((el, idx) => {
      el.addEventListener('click', (e) => {
        e.preventDefault();
        openLightbox(idx);
      });
    });

    if (closeBtn) closeBtn.addEventListener('click', closeLightbox);
    if (prevBtn) prevBtn.addEventListener('click', () => showIndex(currentIndex - 1));
    if (nextBtn) nextBtn.addEventListener('click', () => showIndex(currentIndex + 1));

    modal.addEventListener('click', (e) => {
      if (e.target === modal) closeLightbox();
    });

    window.addEventListener('keydown', (e) => {
      if (modal.classList.contains('hidden')) return;
      if (e.key === 'Escape') closeLightbox();
      if (e.key === 'ArrowLeft') showIndex(currentIndex - 1);
      if (e.key === 'ArrowRight') showIndex(currentIndex + 1);
    });
  }

  /* --------------------------------------------------------------------------
   * 6. Deduplicated WhatsApp Click Tracking (Non-blocking sendBeacon)
   * -------------------------------------------------------------------------- */
  function initWhatsAppClickTracking() {
    document.addEventListener('click', (e) => {
      const link = e.target.closest('a[href*="wa.me"]');
      if (!link) return;

      const uid =
        (window.crypto && crypto.randomUUID && crypto.randomUUID()) ||
        `wa-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;

      let source = link.dataset.waSource || '';
      if (!source) {
        if (link.closest('header')) source = 'navbar';
        else if (link.closest('#hero-heading, section[aria-labelledby="hero-heading"]')) source = 'hero';
        else if (link.closest('#contact, section[aria-labelledby="contact-heading"]')) source = 'contact';
        else if (link.closest('#collections')) source = 'collections';
        else if (link.closest('article')) source = 'product_card';
        else if (link.id === 'primary-inquire-btn') source = 'product_detail';
        else if (link.closest('.fixed')) source = 'floating_button';
        else source = 'hero';
      }

      const payload = JSON.stringify({
        event_uid: uid,
        product_id: link.dataset.productId || null,
        source: source,
      });

      if (navigator.sendBeacon) {
        const blob = new Blob([payload], { type: 'application/json' });
        navigator.sendBeacon('/api/track-whatsapp/', blob);
      } else {
        fetch('/api/track-whatsapp/', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: payload,
          keepalive: true,
        }).catch(() => {});
      }
    });
  }
})();
