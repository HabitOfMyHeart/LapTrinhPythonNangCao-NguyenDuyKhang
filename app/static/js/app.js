document.querySelectorAll('form[data-confirm]').forEach(form => {
  form.addEventListener('submit', event => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});
const toggle = document.querySelector('.menu-toggle');
toggle?.addEventListener('click', () => {
  const open = toggle.getAttribute('aria-expanded') !== 'true';
  toggle.setAttribute('aria-expanded', String(open));
  document.querySelector('#navigation').classList.toggle('open', open);
});
if (toggle) {
  document.documentElement.classList.add('navigation-ready');
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
      toggle.setAttribute('aria-expanded', 'false');
      document.querySelector('#navigation').classList.remove('open');
      toggle.focus();
    }
  });
}
document.querySelectorAll('input[type="file"].file-native').forEach(input => {
  const field = input.closest('.file-field');
  const name = field?.querySelector('[data-file-name]');
  if (!field || !name) return;
  input.addEventListener('change', () => {
    const file = input.files?.[0];
    name.textContent = file
      ? `${file.name} · ${Math.max(1, Math.round(file.size / 1024))} KB`
      : 'Chưa chọn tệp';
    field.classList.toggle('has-file', Boolean(file));
  });
});
document.querySelectorAll('[data-ai-suggest]').forEach(container => {
  const button = container.querySelector('[data-ai-suggest-btn]');
  const status = container.querySelector('[data-ai-suggest-status]');
  const summaryBox = container.querySelector('[data-ai-suggest-summary]');
  const summaryText = container.querySelector('[data-ai-suggest-summary-text]');
  const form = container.closest('form');
  if (!button || !status || !summaryBox || !summaryText || !form) return;
  const originalLabel = button.textContent;
  const showStatus = (message, kind) => {
    status.textContent = message;
    status.classList.toggle('is-error', kind === 'error');
    status.classList.toggle('is-ok', kind === 'ok');
    status.hidden = !message;
  };
  button.addEventListener('click', async () => {
    if (!window.fetch) {
      showStatus('Trình duyệt không hỗ trợ gợi ý tự động. Bạn vẫn có thể tự nhập thẻ bình thường.', 'error');
      return;
    }
    const title = form.querySelector('#title')?.value.trim() || '';
    const source = form.querySelector('#description') || form.querySelector('#body_source');
    const text = source?.value.trim() || '';
    if (`${title} ${text}`.trim().length < 10) {
      showStatus('Vui lòng nhập tiêu đề và mô tả/nội dung (ít nhất 10 ký tự) trước khi gợi ý.', 'error');
      return;
    }
    const csrf = form.querySelector('input[name="csrf_token"]')?.value || '';
    const body = new FormData();
    body.append('title', title);
    body.append('text', text);
    if (csrf) body.append('csrf_token', csrf);
    button.disabled = true;
    button.textContent = 'Đang gợi ý…';
    showStatus('Đang phân tích tiêu đề và nội dung…', '');
    try {
      const headers = { Accept: 'application/json' };
      if (csrf) headers['X-CSRFToken'] = csrf;
      const response = await fetch(button.dataset.aiSuggestUrl, {
        method: 'POST',
        body,
        credentials: 'same-origin',
        headers,
      });
      if (response.redirected) {
        throw new Error('Phiên đăng nhập đã hết hạn. Vui lòng tải lại trang rồi thử lại.');
      }
      if (!response.headers.get('Content-Type')?.includes('application/json')) {
        throw new Error('Không thể nhận phản hồi gợi ý từ máy chủ. Vui lòng thử lại.');
      }
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload.error || 'Không thể gợi ý nội dung lúc này.');
      }
      const tags = Array.isArray(payload.data?.tags) ? payload.data.tags.filter(Boolean) : [];
      const summary = typeof payload.data?.summary === 'string' ? payload.data.summary.trim() : '';
      const tagsInput = form.querySelector('#tags');
      if (tagsInput && tags.length) {
        const existing = tagsInput.value
          .split(',')
          .map(item => item.trim())
          .filter(Boolean);
        const seen = new Set(existing.map(item => item.toLowerCase()));
        tags.forEach(tag => {
          const clean = String(tag).trim();
          if (clean && !seen.has(clean.toLowerCase())) {
            seen.add(clean.toLowerCase());
            existing.push(clean);
          }
        });
        tagsInput.value = existing.join(', ');
        tagsInput.dispatchEvent(new Event('input', { bubbles: true }));
      }
      if (summary) {
        summaryText.textContent = summary;
        summaryBox.hidden = false;
      } else {
        summaryBox.hidden = true;
      }
      if (tagsInput) {
        showStatus(
          tags.length
            ? `Đã điền ${tags.length} thẻ gợi ý và tạo tóm tắt ngắn.`
            : 'Đã tạo bản tóm tắt gợi ý cho nội dung.',
          'ok'
        );
      } else {
        showStatus(
          tags.length
            ? `Đã tạo tóm tắt · Từ khóa nổi bật: ${tags.join(', ')}.`
            : 'Đã tạo bản tóm tắt gợi ý cho bài viết.',
          'ok'
        );
      }
    } catch (failure) {
      showStatus(
        failure instanceof TypeError
          ? 'Mất kết nối tới máy chủ. Kiểm tra mạng rồi thử lại.'
          : failure.message,
        'error'
      );
    } finally {
      button.disabled = false;
      button.textContent = originalLabel;
    }
  });
});

// Preserve non-sensitive form drafts and scroll position across login/logout/reload.
(() => {
  if (!window.sessionStorage) return;
  const pageKey = `${location.pathname}${location.search}`;
  const scrollKey = `techhub:scroll:${pageKey}`;
  try {
    const savedY = Number(sessionStorage.getItem(scrollKey));
    if (Number.isFinite(savedY) && savedY > 0) {
      sessionStorage.removeItem(scrollKey);
      window.scrollTo(0, savedY);
    }
  } catch (_) {}
  document.querySelectorAll('[data-preserve-scroll]').forEach(el => {
    const saveScroll = () => {
      try {
        sessionStorage.setItem(scrollKey, String(window.scrollY || 0));
      } catch (_) {}
    };
    el.addEventListener(el.tagName === 'FORM' ? 'submit' : 'click', saveScroll);
  });

  if (location.pathname.startsWith('/auth/')) return;
  const userScope = document.body.dataset.userScope || 'guest';
  const SKIP_TYPES = new Set(['password', 'hidden', 'file', 'submit', 'button', 'reset']);
  document.querySelectorAll('form').forEach(form => {
    if (form.id === 'ai-form') return;
    if ((form.method || 'get').toLowerCase() !== 'post') return;
    const action = form.getAttribute('action') || '';
    if (action.includes('/auth/') || action.includes('/delete') || action.includes('/bookmark')) return;
    const controls = [...form.querySelectorAll('input, textarea, select')].filter(
      el => el.name && el.name !== 'csrf_token' && !SKIP_TYPES.has((el.type || '').toLowerCase())
    );
    if (!controls.length) return;
    const draftKey = `techhub:${userScope}:draft:${location.pathname}:${action}`;
    try {
      sessionStorage.removeItem(`techhub:draft:${location.pathname}:${action}`);
    } catch (_) {}
    try {
      const raw = sessionStorage.getItem(draftKey);
      if (raw) {
        const data = JSON.parse(raw);
        controls.forEach(el => {
          if (!(el.name in data)) return;
          if (el.type === 'checkbox') el.checked = Boolean(data[el.name]);
          else el.value = String(data[el.name]);
        });
      }
    } catch (_) {}
    const saveDraft = () => {
      const payload = {};
      controls.forEach(el => {
        payload[el.name] = el.type === 'checkbox' ? el.checked : el.value;
      });
      try {
        sessionStorage.setItem(draftKey, JSON.stringify(payload));
      } catch (_) {}
    };
    controls.forEach(el => {
      el.addEventListener('input', saveDraft);
      el.addEventListener('change', saveDraft);
    });
    form.addEventListener('submit', event => {
      if (!event.defaultPrevented) {
        try {
          sessionStorage.removeItem(draftKey);
        } catch (_) {}
      }
    });
  });
})();
