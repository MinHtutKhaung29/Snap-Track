document.addEventListener('DOMContentLoaded', () => {
    const loginForm = document.getElementById('loginForm');
    const emailInput = document.getElementById('email');
    const passwordInput = document.getElementById('password');
    const rememberMeCheckbox = document.getElementById('rememberMe');
    const togglePasswordBtn = document.getElementById('togglePassword');
    const statusMessage = document.getElementById('statusMessage');
    const emailError = document.getElementById('emailError');
    const passwordError = document.getElementById('passwordError');

    if (loginForm && togglePasswordBtn && emailInput && passwordInput) {
        const eyeIcon = togglePasswordBtn.querySelector('.eye-icon');
        const eyeOffIcon = togglePasswordBtn.querySelector('.eye-off-icon');
        const submitBtn = document.getElementById('submitBtn');
        const btnText = submitBtn ? submitBtn.querySelector('.btn-text') : null;
        const btnSpinner = submitBtn ? submitBtn.querySelector('.btn-spinner') : null;

        const savedEmail = localStorage.getItem('snap_saved_email');
        if (savedEmail && rememberMeCheckbox) {
            emailInput.value = savedEmail;
            rememberMeCheckbox.checked = true;
        }

        togglePasswordBtn.addEventListener('click', () => {
            const isPassword = passwordInput.getAttribute('type') === 'password';
            passwordInput.setAttribute('type', isPassword ? 'text' : 'password');
            eyeIcon.classList.toggle('hidden', isPassword);
            eyeOffIcon.classList.toggle('hidden', !isPassword);
            togglePasswordBtn.setAttribute('aria-label', isPassword ? 'Hide password' : 'Show password');
        });

        emailInput.addEventListener('input', () => {
            clearFieldError(emailInput, emailError);
            clearStatus();
        });

        passwordInput.addEventListener('input', () => {
            clearFieldError(passwordInput, passwordError);
            clearStatus();
        });

        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            clearAllErrors();

            const email = emailInput.value.trim();
            const password = passwordInput.value;
            let isValid = true;

            if (!email) {
                setFieldError(emailInput, emailError, 'Email address is required');
                isValid = false;
            } else if (!isValidEmail(email)) {
                setFieldError(emailInput, emailError, 'Please enter a valid email address');
                isValid = false;
            }

            if (!password) {
                setFieldError(passwordInput, passwordError, 'Password is required');
                isValid = false;
            } else if (password.length < 6) {
                setFieldError(passwordInput, passwordError, 'Password must be at least 6 characters');
                isValid = false;
            }

            if (!isValid) return;

            setLoading(true);

            try {
                await new Promise((resolve) => setTimeout(resolve, 1000));

                if (rememberMeCheckbox && rememberMeCheckbox.checked) {
                    localStorage.setItem('snap_saved_email', email);
                } else {
                    localStorage.removeItem('snap_saved_email');
                }

                showStatus('success', 'Signed in successfully! Redirecting...');

                setTimeout(() => {
                    if (window.location.pathname.endsWith('login.html')) {
                        window.location.href = 'category.html';
                    }
                }, 1200);

            } catch (error) {
                showStatus('error', 'Invalid email or password. Please try again.');
            } finally {
                setLoading(false);
            }
        });

        function isValidEmail(email) {
            return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
        }

        function setFieldError(inputEl, errorEl, message) {
            const wrapper = inputEl.closest('.input-wrapper, .neu-input-wrapper');
            if (wrapper) wrapper.classList.add('has-error');
            errorEl.textContent = message;
        }

        function clearFieldError(inputEl, errorEl) {
            const wrapper = inputEl.closest('.input-wrapper, .neu-input-wrapper');
            if (wrapper) wrapper.classList.remove('has-error');
            errorEl.textContent = '';
        }

        function clearAllErrors() {
            clearFieldError(emailInput, emailError);
            clearFieldError(passwordInput, passwordError);
            clearStatus();
        }

        function showStatus(type, message) {
            if (!statusMessage) return;
            statusMessage.className = `neu-status-box status-message ${type}`;
            statusMessage.textContent = message;
        }

        function clearStatus() {
            if (!statusMessage) return;
            statusMessage.className = 'neu-status-box status-message';
            statusMessage.textContent = '';
        }

        function setLoading(isLoading) {
            if (!submitBtn) return;
            submitBtn.disabled = isLoading;
            if (isLoading) {
                if (btnText) btnText.classList.add('hidden');
                if (btnSpinner) btnSpinner.classList.remove('hidden');
            } else {
                if (btnText) btnText.classList.remove('hidden');
                if (btnSpinner) btnSpinner.classList.add('hidden');
            }
        }
    }

    const brandLogo = document.getElementById('brandLogo');
    if (brandLogo) {
        brandLogo.addEventListener('click', () => {
            brandLogo.classList.remove('logo-bounce');
            void brandLogo.offsetWidth;
            brandLogo.classList.add('logo-bounce');
        });
    }

    const categoryItems = document.querySelectorAll('.category-item');
    const categoryModal = document.getElementById('categoryModal');
    const modalTitle = document.getElementById('modalTitle');
    const modalDesc = document.getElementById('modalDesc');
    const modalIcon = document.getElementById('modalIcon');
    const modalClose = document.getElementById('modalClose');

    const categoryDetails = {
        'receipt-scan': {
            title: 'レシート撮影',
            desc: 'レシートをスマホのカメラで撮影するだけで、日付・品目・金額を自動でデータ化します。',
            colorClass: 'cat-teal'
        },
        'expense-history': {
            title: '支出履歴',
            desc: '過去の支出やお買い物履歴を日付順・カテゴリー別にわかりやすく振り返ることができます。',
            colorClass: 'cat-blue'
        },
        'manual-entry': {
            title: '手動登録',
            desc: 'レシートがない出費や現金払いも、金額とカテゴリーを選んでサッと素早く記録できます。',
            colorClass: 'cat-green'
        },
        'expense-charts': {
            title: '支出グラフ',
            desc: '月ごとの支出推移やカテゴリー別割合を円グラフ・棒グラフでひと目で確認できます。',
            colorClass: 'cat-amber'
        },
        'budget-settings': {
            title: '金額設定',
            desc: '今月の全体の予算上限や、食費・日用品などのカテゴリー別の目標金額を設定します。',
            colorClass: 'cat-purple'
        }
    };

    if (categoryItems.length && categoryModal) {
        categoryItems.forEach(item => {
            item.addEventListener('click', () => {
                const key = item.dataset.category;
                const info = categoryDetails[key];
                if (info) {
                    modalTitle.textContent = info.title;
                    modalDesc.textContent = info.desc;
                    modalIcon.className = `modal-icon-header ${info.colorClass}`;
                    const iconSvg = item.querySelector('.category-icon-box svg');
                    if (iconSvg) {
                        modalIcon.innerHTML = iconSvg.outerHTML;
                    }
                    categoryModal.classList.remove('hidden');
                }
            });
        });

        if (modalClose) {
            modalClose.addEventListener('click', () => {
                categoryModal.classList.add('hidden');
            });
        }

        const backdrop = categoryModal.querySelector('.category-modal-backdrop');
        if (backdrop) {
            backdrop.addEventListener('click', () => {
                categoryModal.classList.add('hidden');
            });
        }
    }

    function updateNeuTime() {
        const now = new Date();
        const months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
        const days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

        const monthStr = `${months[now.getMonth()]}, ${now.getFullYear()}`;
        const dayStr = `${days[now.getDay()]}, ${now.getDate()}`;
        let hours = now.getHours();
        const minutes = String(now.getMinutes()).padStart(2, '0');
        const ampm = hours >= 12 ? 'PM' : 'AM';
        hours = hours % 12;
        hours = hours ? hours : 12;
        const timeStr = `${String(hours).padStart(2, '0')}:${minutes} ${ampm}`;

        const monthEls = [document.getElementById('neuMonthYear'), document.getElementById('neuMonthYearLogin')];
        const timeEls = [document.getElementById('neuTime'), document.getElementById('neuTimeLogin')];
        const dayEls = [document.getElementById('neuDayDate'), document.getElementById('neuDayDateLogin')];

        monthEls.forEach(el => { if (el) el.textContent = monthStr; });
        timeEls.forEach(el => { if (el) el.textContent = timeStr; });
        dayEls.forEach(el => { if (el) el.textContent = dayStr; });
    }

    updateNeuTime();
    setInterval(updateNeuTime, 1000);
});