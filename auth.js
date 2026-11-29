/**
 * Neon Auth bridge for the game's plain HTML/JS frontend.
 * Enforces mandatory login (no guest bypass) and provides intelligent fallback between local proxy and cloud auth.
 */
(function () {
  'use strict';

  const CLOUD_AUTH_URL = 'https://ep-quiet-frost-b3acpcrp.neonauth.c-4.ap-southeast-1.aws.neon.tech/neondb/auth';
  const primaryAuthUrl = String(window.NEON_AUTH_URL || '').replace(/\/$/, '');
  let activeAuthUrl = primaryAuthUrl || CLOUD_AUTH_URL;

  let currentUser = null;
  let authMode = 'signin';
  let pendingVerificationEmail = '';
  let pendingResetEmail = '';
  let resetResendTimer = null;
  let resetResendRemaining = 0;

  const $ = id => document.getElementById(id);

  function setStatus(message, type = '') {
    const status = $('auth-status');
    if (!status) return;
    if (!message) {
      status.textContent = '';
      status.className = 'auth-status';
      return;
    }
    const prefixMap = { loading: '⏳ ', success: '✅ ', warning: '⚠️ ', error: '❌ ' };
    const prefix = prefixMap[type] || '';
    const hasIcon = /^(⏳|✅|⚠️|❌)/.test(message);
    status.textContent = hasIcon ? message : `${prefix}${message}`;
    status.className = `auth-status ${type}`.trim();
  }

  function getErrorMessage(payload, fallback) {
    if (payload?.code === 'INVALID_ORIGIN' || /origin/i.test(payload?.message || '')) {
      return 'Lỗi Origin: Vui lòng mở bằng http://localhost:8080 (không dùng file:// hoặc 127.0.0.1)';
    }
    if (payload?.code === 'INVALID_EMAIL_OR_PASSWORD' || /invalid.*password/i.test(payload?.message || '')) {
      return 'Email hoặc mật khẩu không chính xác.';
    }
    if (payload?.code === 'USER_ALREADY_EXISTS' || /user.*exists/i.test(payload?.message || '')) {
      return 'Email này đã được đăng ký tài khoản. Vui lòng chuyển sang tab Đăng nhập.';
    }
    if (payload?.code === 'PASSWORD_TOO_SHORT') {
      return 'Mật khẩu cần ít nhất 8 ký tự.';
    }
    if (payload?.code === 'OTP_EXPIRED' || /otp.*expired/i.test(payload?.message || '')) {
      return 'Mã OTP đã hết hạn. Vui lòng bấm Gửi lại mã mới.';
    }
    if (payload?.code === 'INVALID_OTP' || /invalid.*otp/i.test(payload?.message || '')) {
      return 'Mã OTP không chính xác hoặc đã hết hạn.';
    }
    if (payload?.code === 'TOO_MANY_ATTEMPTS' || /too many attempts/i.test(payload?.message || '')) {
      return 'Bạn đã nhập sai OTP quá nhiều lần. Vui lòng yêu cầu gửi lại mã mới.';
    }
    if (payload?.code === 'USER_NOT_FOUND' || /user.*not.*found/i.test(payload?.message || '')) {
      return 'Không tìm thấy tài khoản với email này.';
    }
    return payload?.error?.message || payload?.message || payload?.error || fallback;
  }

  function getNetworkErrorMessage(error) {
    if (!(error instanceof TypeError) || !/fetch|network/i.test(error.message || '')) {
      return error.message || 'Không thể kết nối Neon Auth.';
    }
    const origin = window.location.origin === 'null' ? 'file://' : window.location.origin;
    return `Không thể kết nối máy chủ xác thực từ ${origin}. Nếu chạy ở máy cục bộ, vui lòng khởi động bằng lệnh: python3 server.py 8080`;
  }

  function recordAuthError(error, context = {}) {
    if (window.gameDebug?.capture) {
      window.gameDebug.capture(error, { scope: 'neon-auth', ...context });
    }
  }

  async function authRequest(path, options = {}) {
    const method = (options.method || 'GET').toUpperCase();
    const isPostLike = ['POST', 'PUT', 'PATCH'].includes(method);
    const hasBody = options.body !== undefined;
    const bodyPayload = hasBody ? options.body : (isPostLike ? {} : undefined);

    const executeFetch = async (targetBase) => {
      return fetch(`${targetBase}/${path.replace(/^\//, '')}`, {
        method,
        credentials: 'include',
        headers: {
          Accept: 'application/json',
          ...(isPostLike || hasBody ? { 'Content-Type': 'application/json' } : {})
        },
        body: bodyPayload !== undefined ? JSON.stringify(bodyPayload) : undefined
      });
    };

    let response;
    try {
      response = await executeFetch(activeAuthUrl);
      // Nếu local proxy trả về 404/501 (ví dụ dev chạy python -m http.server), tự động fallback sang cloud
      if ((response.status === 404 || response.status === 501) && activeAuthUrl !== CLOUD_AUTH_URL) {
        response = await executeFetch(CLOUD_AUTH_URL);
        activeAuthUrl = CLOUD_AUTH_URL;
      }
    } catch (error) {
      // Nếu fetch gặp lỗi kết nối và chưa dùng cloud, thử fallback sang cloud
      if (activeAuthUrl !== CLOUD_AUTH_URL) {
        try {
          response = await executeFetch(CLOUD_AUTH_URL);
          activeAuthUrl = CLOUD_AUTH_URL;
        } catch (fallbackError) {
          recordAuthError(fallbackError, { endpoint: path, method, fallback: true });
          throw fallbackError;
        }
      } else {
        recordAuthError(error, { endpoint: path, method });
        throw error;
      }
    }

    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const error = new Error(getErrorMessage(payload, `Auth thất bại (${response.status}).`));
      recordAuthError(error, { endpoint: path, method, status: response.status, code: payload?.code || '' });
      throw error;
    }
    return payload?.data || payload;
  }

  function extractUser(payload) {
    return payload?.user || payload?.session?.user || null;
  }

  function publishAuthState() {
    const isAuthed = Boolean(currentUser);
    document.body.classList.toggle('auth-required', !isAuthed);

    const closeBtn = $('btn-auth-close');
    if (closeBtn) {
      closeBtn.style.display = isAuthed ? '' : 'none';
    }

    const accountLabel = $('auth-account-label');
    const accountIcon = $('auth-account-icon');
    const accountButton = $('btn-account');
    if (accountLabel) accountLabel.textContent = isAuthed ? (currentUser.name || 'Tài khoản') : 'Đăng nhập';
    if (accountIcon) accountIcon.textContent = isAuthed ? '✅' : '👤';
    if (accountButton) accountButton.title = isAuthed ? 'Mở tài khoản' : 'Đăng nhập tài khoản';

    const loggedOut = $('auth-logged-out');
    const loggedIn = $('auth-logged-in');
    if (loggedOut) loggedOut.classList.toggle('hidden', isAuthed);
    if (loggedIn) loggedIn.classList.toggle('hidden', !isAuthed);
    if (currentUser) {
      setStatus('');
      if ($('auth-user-name')) $('auth-user-name').textContent = currentUser.name || 'Đạo hữu vô danh';
      if ($('auth-user-email')) $('auth-user-email').textContent = currentUser.email || '';
      if ($('auth-session-status')) $('auth-session-status').textContent = 'Phiên Neon Auth đang hoạt động.';
    }

    window.dispatchEvent(new CustomEvent('neon-auth-change', { detail: { user: currentUser } }));
  }

  function stopResetCooldown() {
    if (resetResendTimer) {
      clearInterval(resetResendTimer);
      resetResendTimer = null;
    }
    resetResendRemaining = 0;
    const resendBtn = $('btn-auth-resend-reset-otp');
    if (resendBtn) {
      resendBtn.disabled = false;
      resendBtn.textContent = '🔄 Gửi lại mã OTP';
    }
  }

  function startResetCooldown(seconds = 30) {
    stopResetCooldown();
    resetResendRemaining = seconds;
    const resendBtn = $('btn-auth-resend-reset-otp');
    if (!resendBtn) return;
    const renderBtn = () => {
      if (!resendBtn) return;
      if (resetResendRemaining > 0) {
        resendBtn.disabled = true;
        resendBtn.textContent = `Gửi lại sau ${resetResendRemaining}s`;
      } else {
        stopResetCooldown();
      }
    };
    renderBtn();
    resetResendTimer = setInterval(() => {
      resetResendRemaining -= 1;
      renderBtn();
    }, 1000);
  }

  function syncOtpBoxesFromValue(targetId, value) {
    const grid = document.querySelector(`[data-otp-grid="${targetId}"]`);
    if (!grid) return;
    const digits = String(value || '').replace(/\D/g, '').slice(0, 6);
    const boxes = Array.from(grid.querySelectorAll('.otp-pin-box'));
    boxes.forEach((box, idx) => {
      box.value = digits[idx] || '';
      box.classList.toggle('filled', Boolean(box.value));
    });
  }

  function setOtpValue(targetId, value) {
    const clean = String(value || '').replace(/\s+/g, '').slice(0, 8);
    const backing = $(targetId);
    if (backing) backing.value = clean;
    syncOtpBoxesFromValue(targetId, clean);
  }

  function initOtpGrids() {
    document.querySelectorAll('[data-otp-grid]').forEach(grid => {
      const targetId = grid.getAttribute('data-otp-grid');
      const boxes = Array.from(grid.querySelectorAll('.otp-pin-box'));
      const syncToBacking = () => {
        const joined = boxes.map(b => b.value.trim()).join('');
        const backing = $(targetId);
        if (backing) backing.value = joined;
        boxes.forEach(b => b.classList.toggle('filled', Boolean(b.value)));
        return joined;
      };

      boxes.forEach((box, index) => {
        box.addEventListener('input', () => {
          const digits = box.value.replace(/\D/g, '');
          if (digits.length > 1) {
            setOtpValue(targetId, digits);
            const focusIdx = Math.min(boxes.length - 1, digits.length);
            boxes[focusIdx]?.focus();
            return;
          }
          box.value = digits.slice(0, 1);
          const joined = syncToBacking();
          if (box.value && index < boxes.length - 1) {
            boxes[index + 1]?.focus();
          } else if (joined.length === 6 && targetId === 'auth-reset-otp') {
            $('auth-reset-password')?.focus();
          }
        });

        box.addEventListener('keydown', event => {
          if (event.key === 'Backspace' && !box.value && index > 0) {
            event.preventDefault();
            boxes[index - 1].value = '';
            syncToBacking();
            boxes[index - 1]?.focus();
          } else if (event.key === 'ArrowLeft' && index > 0) {
            event.preventDefault();
            boxes[index - 1]?.focus();
          } else if (event.key === 'ArrowRight' && index < boxes.length - 1) {
            event.preventDefault();
            boxes[index + 1]?.focus();
          }
        });

        box.addEventListener('paste', event => {
          const pasted = (event.clipboardData || window.clipboardData)?.getData('text') || '';
          const digits = pasted.replace(/\D/g, '');
          if (!digits) return;
          event.preventDefault();
          setOtpValue(targetId, digits);
          if (digits.length >= 6 && targetId === 'auth-reset-otp') {
            $('auth-reset-password')?.focus();
          } else {
            boxes[Math.min(boxes.length - 1, digits.length)]?.focus();
          }
        });
      });
    });

    document.querySelectorAll('[data-toggle-pw]').forEach(btn => {
      btn.addEventListener('click', () => {
        const input = $(btn.getAttribute('data-toggle-pw'));
        if (!input) return;
        const nextType = input.type === 'password' ? 'text' : 'password';
        input.type = nextType;
        btn.textContent = nextType === 'text' ? '🙈' : '👁️';
      });
    });
  }

  function showForgotStep(step) {
    const isResetStep = step === 'reset';
    $('auth-forgot-email-form')?.classList.toggle('hidden', isResetStep);
    $('auth-forgot-reset-form')?.classList.toggle('hidden', !isResetStep);
    const pill1 = $('forgot-step-pill-1');
    const pill2 = $('forgot-step-pill-2');
    if (pill1) {
      pill1.classList.toggle('active', !isResetStep);
      pill1.classList.toggle('done', isResetStep);
    }
    if (pill2) {
      pill2.classList.toggle('active', isResetStep);
      pill2.classList.remove('done');
    }
    const noteEl = $('auth-forgot-sent-note');
    if (isResetStep && noteEl) {
      const targetEmail = pendingResetEmail || $('auth-forgot-email')?.value.trim() || 'email của bạn';
      noteEl.textContent = `📩 Đã gửi mã 6 số tới ${targetEmail} (kiểm tra cả Thư rác/Spam)`;
    }
    if (isResetStep) {
      const firstBox = document.querySelector('[data-otp-grid="auth-reset-otp"] .otp-pin-box');
      if (firstBox) firstBox.focus();
      else $('auth-reset-otp')?.focus();
    } else {
      $('auth-forgot-email')?.focus();
    }
  }

  function setMode(mode) {
    authMode = mode === 'signup' ? 'signup' : (mode === 'forgot' ? 'forgot' : 'signin');
    const isSignup = authMode === 'signup';
    const isForgot = authMode === 'forgot';
    const isSignin = authMode === 'signin';

    const signinTab = $('btn-auth-signin-mode');
    const signupTab = $('btn-auth-signup-mode');
    signinTab?.classList.toggle('active', isSignin);
    signupTab?.classList.toggle('active', isSignup);
    signinTab?.setAttribute('aria-selected', isSignin ? 'true' : 'false');
    signupTab?.setAttribute('aria-selected', isSignup ? 'true' : 'false');

    $('auth-intro-text')?.classList.toggle('hidden', isForgot);
    $('auth-form')?.classList.toggle('hidden', isForgot);
    $('auth-forgot-section')?.classList.toggle('hidden', !isForgot);
    $('auth-name-field')?.classList.toggle('hidden', !isSignup);
    $('auth-forgot-link-row')?.classList.toggle('hidden', !isSignin);

    const submit = $('btn-auth-submit');
    if (submit) submit.textContent = isSignup ? 'Tạo tài khoản' : 'Đăng nhập';
    const password = $('auth-password');
    if (password) password.autocomplete = isSignup ? 'new-password' : 'current-password';
    $('auth-verify-section')?.classList.add('hidden');
    setStatus('');

    if (isForgot) {
      const signInEmail = $('auth-email')?.value.trim() || '';
      const forgotEmailInput = $('auth-forgot-email');
      if (forgotEmailInput && !forgotEmailInput.value.trim() && signInEmail) {
        forgotEmailInput.value = signInEmail;
      }
      setOtpValue('auth-reset-otp', '');
      if ($('auth-reset-password')) $('auth-reset-password').value = '';
      if ($('auth-reset-password-confirm')) $('auth-reset-password-confirm').value = '';
      showForgotStep('email');
    } else {
      stopResetCooldown();
    }
  }

  function openModal() {
    $('auth-modal')?.classList.remove('hidden');
    const closeBtn = $('btn-auth-close');
    if (closeBtn) {
      closeBtn.style.display = currentUser ? '' : 'none';
    }
    if (currentUser) publishAuthState();
    else if (authMode === 'forgot') $('auth-forgot-email')?.focus();
    else $('auth-email')?.focus();
  }

  function closeModal(force = false) {
    // Bắt buộc đăng nhập: không thể đóng modal khi chưa có tài khoản
    if (!currentUser && !force) {
      setStatus('Cõi Tu Tiên yêu cầu đạo hữu đăng nhập trước khi bước vào tiên đồ.', 'warning');
      return;
    }
    stopResetCooldown();
    $('auth-modal')?.classList.add('hidden');
  }

  async function refreshSession() {
    try {
      const payload = await authRequest('get-session');
      currentUser = extractUser(payload);
    } catch (error) {
      currentUser = null;
      console.info('Neon Auth session chưa sẵn sàng:', error.message);
    }
    publishAuthState();
    return currentUser;
  }

  async function submitAuth(event) {
    event.preventDefault();
    const email = $('auth-email')?.value.trim();
    const password = $('auth-password')?.value || '';
    const name = $('auth-name')?.value.trim() || 'Đạo hữu';
    const submit = $('btn-auth-submit');

    if (!email || !password) {
      setStatus('Vui lòng nhập email và mật khẩu.', 'error');
      return;
    }
    if (authMode === 'signup' && password.length < 8) {
      setStatus('Mật khẩu cần ít nhất 8 ký tự.', 'error');
      return;
    }

    if (submit) {
      submit.disabled = true;
      submit.textContent = authMode === 'signup' ? 'Đang lập đạo...' : 'Đang đăng nhập...';
    }
    setStatus('Đang kết nối máy chủ xác thực...', 'loading');

    try {
      const path = authMode === 'signup' ? 'sign-up/email' : 'sign-in/email';
      const body = authMode === 'signup'
        ? { email, password, name }
        : { email, password, rememberMe: true };
      const payload = await authRequest(path, { method: 'POST', body });
      currentUser = payload?.session ? extractUser(payload) : await refreshSession();
      publishAuthState();

      if (!currentUser && authMode === 'signup') {
        pendingVerificationEmail = email;
        $('auth-verify-section')?.classList.remove('hidden');
        setStatus('Đăng ký thành công. Hãy kiểm tra xác minh email rồi đăng nhập.', 'success');
        return;
      }
      if (!currentUser) throw new Error('Đăng nhập thành công nhưng chưa nhận được session.');
      setStatus(authMode === 'signup' ? 'Tạo tài khoản thành công!' : 'Đăng nhập thành công!', 'success');
      setTimeout(() => closeModal(true), 700);
    } catch (error) {
      setStatus(getNetworkErrorMessage(error), 'error');
    } finally {
      if (submit) {
        submit.disabled = false;
        submit.textContent = authMode === 'signup' ? 'Tạo tài khoản' : 'Đăng nhập';
      }
    }
  }

  async function requestPasswordReset(isResend = false) {
    const email = (isResend ? (pendingResetEmail || $('auth-forgot-email')?.value) : $('auth-forgot-email')?.value || '').trim();
    if (!email || !email.includes('@')) {
      setStatus('Vui lòng nhập địa chỉ email hợp lệ.', 'error');
      $('auth-forgot-email')?.focus();
      return;
    }

    const sendBtn = $('btn-auth-send-reset-otp');
    const resendBtn = $('btn-auth-resend-reset-otp');
    if (sendBtn && !isResend) {
      sendBtn.disabled = true;
      sendBtn.textContent = 'Đang gửi mã OTP...';
    }
    if (resendBtn && isResend) {
      resendBtn.disabled = true;
    }
    setStatus('Đang yêu cầu gửi mã OTP đặt lại mật khẩu...', 'loading');

    try {
      await authRequest('email-otp/request-password-reset', {
        method: 'POST',
        body: { email }
      });
      pendingResetEmail = email;
      showForgotStep('reset');
      startResetCooldown(30);
      setStatus(`Đã gửi mã OTP tới ${email}. Vui lòng kiểm tra email và đặt mật khẩu mới.`, 'success');
    } catch (error) {
      setStatus(getNetworkErrorMessage(error), 'error');
      if (resendBtn && isResend) resendBtn.disabled = false;
    } finally {
      if (sendBtn && !isResend) {
        sendBtn.disabled = false;
        sendBtn.textContent = '📩 Gửi mã OTP khôi phục';
      }
    }
  }

  async function submitPasswordReset(event) {
    event.preventDefault();
    const email = (pendingResetEmail || $('auth-forgot-email')?.value || '').trim();
    const otp = ($('auth-reset-otp')?.value || '').trim();
    const newPassword = $('auth-reset-password')?.value || '';
    const confirmPassword = $('auth-reset-password-confirm')?.value || '';

    if (!email || !email.includes('@')) {
      setStatus('Vui lòng nhập email tài khoản.', 'error');
      showForgotStep('email');
      return;
    }
    if (!otp || otp.length < 4) {
      setStatus('Vui lòng nhập đầy đủ mã OTP đã gửi về email.', 'error');
      const targetBox = Array.from(document.querySelectorAll('[data-otp-grid="auth-reset-otp"] .otp-pin-box')).find(b => !b.value)
        || document.querySelector('[data-otp-grid="auth-reset-otp"] .otp-pin-box');
      if (targetBox) targetBox.focus();
      else $('auth-reset-otp')?.focus();
      return;
    }
    if (newPassword.length < 8) {
      setStatus('Mật khẩu mới cần ít nhất 8 ký tự.', 'error');
      $('auth-reset-password')?.focus();
      return;
    }
    if (newPassword !== confirmPassword) {
      setStatus('Mật khẩu xác nhận chưa trùng khớp.', 'error');
      $('auth-reset-password-confirm')?.focus();
      return;
    }

    const submitBtn = $('btn-auth-reset-submit');
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = 'Đang cập nhật mật khẩu...';
    }
    setStatus('Đang xác minh OTP và đổi mật khẩu...', 'loading');

    try {
      await authRequest('email-otp/reset-password', {
        method: 'POST',
        body: { email, otp, password: newPassword }
      });
      pendingResetEmail = '';
      stopResetCooldown();
      setOtpValue('auth-reset-otp', '');
      if ($('auth-reset-password')) $('auth-reset-password').value = '';
      if ($('auth-reset-password-confirm')) $('auth-reset-password-confirm').value = '';
      setMode('signin');
      if ($('auth-email')) $('auth-email').value = email;
      if ($('auth-password')) $('auth-password').value = '';
      setStatus('Đặt lại mật khẩu thành công! Mời đạo hữu đăng nhập bằng mật khẩu mới.', 'success');
      $('auth-password')?.focus();
    } catch (error) {
      setStatus(getNetworkErrorMessage(error), 'error');
    } finally {
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = '🔓 Xác nhận đổi mật khẩu';
      }
    }
  }

  async function verifyEmail() {
    const email = pendingVerificationEmail || $('auth-email')?.value.trim();
    const otp = $('auth-otp')?.value.trim();
    if (!email || !otp) {
      setStatus('Vui lòng nhập mã xác minh.', 'error');
      return;
    }

    const button = $('btn-auth-verify');
    if (button) button.disabled = true;
    setStatus('Đang xác minh email...', 'loading');
    try {
      await authRequest('email-otp/verify-email', {
        method: 'POST',
        body: { email, otp }
      });
      setMode('signin');
      $('auth-verify-section')?.classList.add('hidden');
      if ($('auth-email')) $('auth-email').value = email;
      if ($('auth-password')) $('auth-password').value = '';
      setStatus('Xác minh thành công. Bạn có thể đăng nhập.', 'success');
      $('auth-password')?.focus();
    } catch (error) {
      setStatus(error.message || 'Mã xác minh không hợp lệ.', 'error');
    } finally {
      if (button) button.disabled = false;
    }
  }

  async function signOut() {
    const button = $('btn-auth-signout');
    if (button) button.disabled = true;
    try {
      await authRequest('sign-out', { method: 'POST' });
    } catch (error) {
      console.warn('Đăng xuất Neon Auth:', error.message);
    } finally {
      currentUser = null;
      pendingResetEmail = '';
      publishAuthState();
      setMode('signin');
      openModal();
      setStatus('Đã đăng xuất tài khoản.', 'success');
      if (button) button.disabled = false;
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    $('btn-account')?.addEventListener('click', openModal);
    $('btn-auth-close')?.addEventListener('click', () => closeModal());
    $('btn-auth-signin-mode')?.addEventListener('click', () => setMode('signin'));
    $('btn-auth-signup-mode')?.addEventListener('click', () => setMode('signup'));
    $('btn-auth-forgot-mode')?.addEventListener('click', () => setMode('forgot'));
    $('btn-auth-back-signin')?.addEventListener('click', () => setMode('signin'));
    $('btn-auth-clear-otp')?.addEventListener('click', () => {
      setOtpValue('auth-reset-otp', '');
      document.querySelector('[data-otp-grid="auth-reset-otp"] .otp-pin-box')?.focus();
    });
    initOtpGrids();
    $('btn-auth-change-reset-email')?.addEventListener('click', () => {
      setStatus('');
      showForgotStep('email');
    });
    $('btn-auth-have-otp')?.addEventListener('click', () => {
      const email = $('auth-forgot-email')?.value.trim() || '';
      if (!email || !email.includes('@')) {
        setStatus('Vui lòng nhập email tài khoản trước khi nhập mã OTP.', 'warning');
        $('auth-forgot-email')?.focus();
        return;
      }
      pendingResetEmail = email;
      setStatus('');
      showForgotStep('reset');
    });
    $('auth-forgot-email-form')?.addEventListener('submit', event => {
      event.preventDefault();
      requestPasswordReset(false);
    });
    $('btn-auth-resend-reset-otp')?.addEventListener('click', () => requestPasswordReset(true));
    $('auth-forgot-reset-form')?.addEventListener('submit', submitPasswordReset);
    $('auth-form')?.addEventListener('submit', submitAuth);
    $('btn-auth-verify')?.addEventListener('click', verifyEmail);
    $('btn-auth-signout')?.addEventListener('click', signOut);
    $('auth-modal')?.addEventListener('click', event => {
      // Chỉ cho phép đóng khi click ra ngoài nếu ĐÃ đăng nhập
      if (event.target.id === 'auth-modal' && currentUser) {
        closeModal();
      }
    });
    setMode('signin');
    refreshSession().then(user => {
      if (!user) {
        document.body.classList.add('auth-required');
        openModal();
      }
    });
  });

  window.neonAuth = {
    getUser: () => currentUser,
    refreshSession,
    open: openModal,
    close: closeModal,
    signOut
  };
})();
