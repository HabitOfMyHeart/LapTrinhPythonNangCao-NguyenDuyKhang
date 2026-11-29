(() => {
  const form = document.querySelector('#ai-form');
  if (!form) return;
  const question = form.querySelector('#question');
  const provider = form.querySelector('#provider');
  const consent = form.querySelector('#consent');
  const submit = form.querySelector('[type="submit"]');
  const error = form.querySelector('#ai-error');
  const wait = form.querySelector('.ai-wait');
  const waitText = form.querySelector('#ai-wait-text');
  const conversation = document.querySelector('#ai-conversation');
  const welcome = document.querySelector('#ai-welcome');
  const clear = document.querySelector('#ai-clear');
  const submitLabel = submit.value;
  let pending = false;

  const updateCount = () => {
    document.querySelector('#ai-count').textContent = `${question.value.length}/1200`;
  };
  const CLOUD_PROVIDERS = new Set(['openrouter', 'gemini']);
  const isCloudProvider = () => CLOUD_PROVIDERS.has(provider.value);
  const updateProvider = () => {
    const cloud = isCloudProvider();
    document.querySelector('#ai-consent').hidden = !cloud;
    consent.required = cloud;
  };
  const showError = message => {
    error.textContent = message;
    error.hidden = false;
    error.focus();
  };
  const setPending = value => {
    pending = value;
    submit.disabled = value;
    provider.disabled = value;
    consent.disabled = value;
    question.readOnly = value;
    clear.disabled = value;
    submit.value = value ? 'Đang trả lời…' : submitLabel;
    form.setAttribute('aria-busy', String(value));
    wait.hidden = !value;
  };

  const userScope = document.body.dataset.userScope || 'guest';
  const STATE_KEY = `techhub:${userScope}:ai:state`;
  try {
    sessionStorage.removeItem('techhub:ai:state');
  } catch (_) {}
  const saveState = () => {
    try {
      sessionStorage.setItem(
        STATE_KEY,
        JSON.stringify({
          html: conversation.innerHTML,
          question: question.value,
          provider: provider.value,
          consent: consent.checked,
        })
      );
    } catch (_) {}
  };
  const clearState = () => {
    try {
      sessionStorage.removeItem(STATE_KEY);
    } catch (_) {}
  };
  if (!conversation.children.length) {
    try {
      const raw = sessionStorage.getItem(STATE_KEY);
      if (raw) {
        const saved = JSON.parse(raw);
        if (typeof saved.provider === 'string' && [...provider.options].some(o => o.value === saved.provider)) {
          provider.value = saved.provider;
        }
        if (typeof saved.consent === 'boolean') consent.checked = saved.consent;
        if (typeof saved.question === 'string' && !question.value) question.value = saved.question;
        if (typeof saved.html === 'string' && saved.html.trim()) {
          conversation.innerHTML = saved.html;
          welcome.hidden = true;
          conversation.hidden = false;
        }
      }
    } catch (_) {}
  }

  question.addEventListener('input', () => {
    updateCount();
    saveState();
  });
  provider.addEventListener('change', () => {
    updateProvider();
    saveState();
  });
  consent.addEventListener('change', saveState);
  question.addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && event.key === 'Enter' && !event.isComposing) {
      event.preventDefault();
      if (!pending) form.requestSubmit();
    }
  });
  document.querySelectorAll('[data-ai-question]').forEach(button => {
    button.addEventListener('click', () => {
      if (pending) return;
      question.value = button.dataset.aiQuestion;
      updateCount();
      saveState();
      question.focus();
    });
  });
  clear.hidden = !conversation.children.length;
  clear.addEventListener('click', () => {
    if (pending) return;
    conversation.replaceChildren();
    conversation.hidden = true;
    welcome.hidden = false;
    clear.hidden = true;
    error.hidden = true;
    clearState();
    question.focus();
  });
  updateCount();
  updateProvider();

  if (!window.fetch || !window.AbortController) return;
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (pending) return;
    if (question.value.trim().length < 3) {
      showError('Câu hỏi cần từ 3 đến 1200 ký tự.');
      return;
    }
    if (isCloudProvider() && !consent.checked) {
      showError('Vui lòng đồng ý gửi câu hỏi tới nhà cung cấp AI đám mây hoặc chọn Ollama cục bộ / demo offline.');
      return;
    }
    const body = new FormData(form);
    const recentTurns = [...conversation.querySelectorAll('.ai-exchange')]
      .slice(-4)
      .map(node => ({
        question: node.querySelector('.ai-question p')?.textContent?.trim() || '',
        answer: node.querySelector('.ai-answer')?.textContent?.trim() || '',
      }))
      .filter(turn => turn.question && turn.answer);
    if (recentTurns.length) {
      body.append('history', JSON.stringify(recentTurns));
    }
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), Number(form.dataset.timeout));
    const slow = window.setTimeout(() => {
      waitText.textContent = 'Model miễn phí đang phản hồi chậm. Bạn có thể tiếp tục chờ…';
    }, 20000);
    error.hidden = true;
    form.querySelectorAll('.field-error').forEach(node => { node.textContent = ''; });
    waitText.textContent = 'Đang tìm học liệu và chuẩn bị câu trả lời…';
    setPending(true);
    try {
      const response = await fetch(form.action, {
        method: 'POST', body, credentials: 'same-origin',
        headers: {Accept: 'application/json'}, signal: controller.signal,
      });
      if (response.redirected) {
        throw new Error('Phiên đăng nhập đã hết hạn. Hãy mở trang đăng nhập ở tab khác rồi tải lại trang này.');
      }
      if (!response.headers.get('Content-Type')?.includes('application/json')) {
        throw new Error(response.status === 400
          ? 'Phiên biểu mẫu đã hết hạn. Sao chép câu hỏi rồi tải lại trang để gửi tiếp.'
          : 'Máy chủ chưa thể trả lời. Câu hỏi vẫn được giữ lại; vui lòng thử lại sau.');
      }
      const payload = await response.json();
      if (!response.ok) {
        Object.entries(payload.fields || {}).forEach(([name, messages]) => {
          const target = document.getElementById(`${name}-errors`);
          if (target) target.textContent = messages.join(' ');
        });
        throw new Error(payload.error || 'Không thể gửi câu hỏi. Vui lòng thử lại.');
      }
      if (typeof payload.data?.html !== 'string') {
        throw new Error('Máy chủ trả về dữ liệu không hợp lệ. Vui lòng thử lại.');
      }
      // This same-origin fragment is rendered by Jinja with autoescaping enabled.
      conversation.insertAdjacentHTML('beforeend', payload.data.html);
      welcome.hidden = true;
      conversation.hidden = false;
      clear.hidden = false;
      conversation.scrollTop = conversation.lastElementChild.offsetTop;
      question.value = '';
      updateCount();
      saveState();
      question.focus();
    } catch (failure) {
      showError(failure.name === 'AbortError'
        ? 'Model phản hồi quá lâu. Câu hỏi vẫn được giữ lại; hãy thử lại sau hoặc chọn demo offline.'
        : failure instanceof TypeError
          ? 'Mất kết nối với máy chủ. Kiểm tra mạng rồi gửi lại; câu hỏi vẫn được giữ lại.'
          : failure.message);
    } finally {
      window.clearTimeout(timeout);
      window.clearTimeout(slow);
      setPending(false);
    }
  });
})();
