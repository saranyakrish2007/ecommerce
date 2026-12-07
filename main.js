(function () {
  function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) {
      return parts.pop().split(';').shift();
    }
    return '';
  }

  function getCsrfToken(form) {
    const input = form ? form.querySelector('input[name="csrfmiddlewaretoken"]') : null;
    if (input && input.value) {
      return input.value;
    }
    const meta = document.querySelector('meta[name="csrf-token"]');
    return (meta && meta.content) || getCookie('csrftoken');
  }

  function showToast(message, cartUrl) {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = 'toast';

    const text = document.createElement('span');
    text.textContent = message;
    toast.appendChild(text);

    if (cartUrl) {
      const link = document.createElement('a');
      link.href = cartUrl;
      link.textContent = 'View cart';
      toast.appendChild(link);
    }

    container.appendChild(toast);
    setTimeout(() => {
      toast.remove();
    }, 3400);
  }

  function updateCartBadge(count) {
    document.querySelectorAll('.js-cart-count').forEach((badge) => {
      badge.textContent = count;
      badge.classList.remove('pop');
      void badge.offsetWidth;
      badge.classList.add('pop');
    });
  }

  // Mobile nav toggle
  const menuBtn = document.querySelector('.js-mobile-menu-btn');
  const navActions = document.querySelector('.js-nav-actions');
  if (menuBtn && navActions) {
    menuBtn.addEventListener('click', () => {
      navActions.classList.toggle('open');
    });
  }

  // Dismiss flash messages
  document.querySelectorAll('.js-alert-close').forEach((btn) => {
    btn.addEventListener('click', () => {
      const alert = btn.closest('.alert');
      if (alert) alert.remove();
    });
  });

  // Sort dropdown auto-submit
  const sortSelect = document.querySelector('.js-sort-select');
  if (sortSelect && sortSelect.form) {
    sortSelect.addEventListener('change', () => {
      sortSelect.form.submit();
    });
  }

  // Product detail quantity stepper
  document.querySelectorAll('.js-detail-stepper').forEach((stepper) => {
    const input = stepper.querySelector('input[name="quantity"]');
    const maxStock = parseInt(stepper.dataset.maxStock || '99', 10);
    const decBtn = stepper.querySelector('[data-step="dec"]');
    const incBtn = stepper.querySelector('[data-step="inc"]');

    if (decBtn && input) {
      decBtn.addEventListener('click', () => {
        const val = Math.max(1, parseInt(input.value || '1', 10) - 1);
        input.value = val;
      });
    }
    if (incBtn && input) {
      incBtn.addEventListener('click', () => {
        const val = Math.min(maxStock, parseInt(input.value || '1', 10) + 1);
        input.value = val;
      });
    }
  });

  // AJAX Add to Cart
  document.querySelectorAll('.js-add-to-cart-form').forEach((form) => {
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const submitBtn = form.querySelector('button[type="submit"]');
      const originalText = submitBtn ? submitBtn.textContent : '';
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = 'Adding...';
      }

      try {
        const response = await fetch(form.action, {
          method: 'POST',
          headers: {
            'X-Requested-With': 'XMLHttpRequest',
            'X-CSRFToken': getCsrfToken(form),
            Accept: 'application/json',
          },
          body: new FormData(form),
        });
        const data = await response.json();
        if (!response.ok || !data.ok) {
          showToast(data.message || 'Could not add item to cart.');
        } else {
          updateCartBadge(data.cart_count);
          showToast(data.message, form.dataset.cartUrl || '/cart/');
        }
      } catch (err) {
        form.submit();
      } finally {
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = originalText;
        }
      }
    });
  });

  // Cart page live quantity updates & removals
  function updateCartSummaryDom(data) {
    const subtotalEl = document.querySelector('.js-cart-subtotal');
    const shippingEl = document.querySelector('.js-cart-shipping');
    const totalEl = document.querySelector('.js-cart-total');
    const progressText = document.querySelector('.js-shipping-text');
    const progressFill = document.querySelector('.js-shipping-fill');

    if (subtotalEl) subtotalEl.textContent = `$${data.subtotal}`;
    if (shippingEl) {
      shippingEl.textContent =
        parseFloat(data.shipping) === 0 ? 'Free' : `$${data.shipping}`;
    }
    if (totalEl) totalEl.textContent = `$${data.total}`;
    updateCartBadge(data.cart_count);

    if (progressText && progressFill) {
      const threshold = parseFloat(progressFill.dataset.threshold || '100');
      const subtotalNum = parseFloat(data.subtotal);
      const pct = Math.min(100, Math.round((subtotalNum / threshold) * 100));
      progressFill.style.width = `${pct}%`;
      if (subtotalNum >= threshold) {
        progressText.textContent = 'You unlocked free standard shipping!';
      } else {
        const remaining = (threshold - subtotalNum).toFixed(2);
        progressText.textContent = `Add $${remaining} more for free standard shipping.`;
      }
    }
  }

  document.querySelectorAll('.js-cart-row').forEach((row) => {
    const updateForm = row.querySelector('.js-cart-update-form');
    const removeForm = row.querySelector('.js-cart-remove-form');
    const qtyInput = row.querySelector('.js-cart-qty-input');
    const lineTotalEl = row.querySelector('.js-line-total');
    const maxStock = parseInt(row.dataset.maxStock || '99', 10);

    async function submitQty(newQty) {
      if (!updateForm) return;
      const formData = new FormData(updateForm);
      formData.set('quantity', String(newQty));
      try {
        const res = await fetch(updateForm.action, {
          method: 'POST',
          headers: {
            'X-Requested-With': 'XMLHttpRequest',
            'X-CSRFToken': getCsrfToken(updateForm),
            Accept: 'application/json',
          },
          body: formData,
        });
        const data = await res.json();
        if (!res.ok || !data.ok) return;

        if (data.removed) {
          row.remove();
        } else {
          if (qtyInput) qtyInput.value = data.item_quantity;
          if (lineTotalEl) lineTotalEl.textContent = `$${data.line_total}`;
        }
        updateCartSummaryDom(data);
        showToast(data.message);
        if (data.cart_count === 0) {
          window.location.reload();
        }
      } catch (err) {
        updateForm.submit();
      }
    }

    row.querySelectorAll('.js-cart-step').forEach((btn) => {
      btn.addEventListener('click', () => {
        const current = parseInt((qtyInput && qtyInput.value) || '1', 10);
        const delta = btn.dataset.step === 'inc' ? 1 : -1;
        const nextVal = Math.min(maxStock, current + delta);
        submitQty(nextVal);
      });
    });

    if (qtyInput) {
      qtyInput.addEventListener('change', () => {
        const parsed = parseInt(qtyInput.value || '1', 10);
        const clamped = Number.isNaN(parsed) ? 1 : Math.min(maxStock, parsed);
        submitQty(clamped);
      });
    }

    if (removeForm) {
      removeForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        try {
          const res = await fetch(removeForm.action, {
            method: 'POST',
            headers: {
              'X-Requested-With': 'XMLHttpRequest',
              'X-CSRFToken': getCsrfToken(removeForm),
              Accept: 'application/json',
            },
            body: new FormData(removeForm),
          });
          const data = await res.json();
          if (res.ok && data.ok) {
            row.remove();
            updateCartSummaryDom(data);
            showToast(data.message);
            if (data.cart_count === 0) {
              window.location.reload();
            }
          }
        } catch (err) {
          removeForm.submit();
        }
      });
    }
  });

  // Password visibility toggles
  document.querySelectorAll('.js-password-toggle').forEach((btn) => {
    btn.addEventListener('click', () => {
      const targetId = btn.dataset.target;
      const input = document.getElementById(targetId);
      if (!input) return;
      const isHidden = input.type === 'password';
      input.type = isHidden ? 'text' : 'password';
      btn.textContent = isHidden ? 'Hide' : 'Show';
    });
  });

  // Live password match hint on registration form
  const pass1 = document.getElementById('id_password1');
  const pass2 = document.getElementById('id_password2');
  const matchHint = document.getElementById('password-match-hint');
  if (pass1 && pass2 && matchHint) {
    const checkMatch = () => {
      if (!pass2.value) {
        matchHint.textContent = '';
        return;
      }
      if (pass1.value === pass2.value) {
        matchHint.textContent = 'Passwords match.';
        matchHint.style.color = '#1f6b47';
      } else {
        matchHint.textContent = 'Passwords do not match yet.';
        matchHint.style.color = '#a63232';
      }
    };
    pass1.addEventListener('input', checkMatch);
    pass2.addEventListener('input', checkMatch);
  }
})();
