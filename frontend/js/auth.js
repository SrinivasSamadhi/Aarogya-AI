/**
 * auth.js – AarogyaAI Login & Registration Logic
 * Handles form submissions for patient-login, doctor-login, and patient-register pages.
 */

(function () {
    'use strict';

    const API_BASE = `${window.location.origin}/api`;

    // ── Utility ─────────────────────────────────────────────────────────────────

    function showError(elId, msg) {
        const el = document.getElementById(elId);
        if (!el) return;
        el.textContent = msg;
        el.classList.remove('d-none');
        el.style.display = 'block';
    }

    function hideError(elId) {
        const el = document.getElementById(elId);
        if (el) { el.classList.add('d-none'); el.style.display = 'none'; }
    }

    function setLoading(btnId, loading) {
        const btn = document.getElementById(btnId);
        if (!btn) return;
        btn.disabled = loading;
        btn.innerHTML = loading
            ? '<span class="spinner-border spinner-border-sm me-2" role="status"></span>Please wait…'
            : btn.dataset.label || 'Submit';
    }

    function storePatientSession(token, user) {
        localStorage.setItem('token', token);
        localStorage.setItem('user', JSON.stringify(user));
        localStorage.removeItem('doctor');
    }

    function storeDoctorSession(token, doctor) {
        localStorage.setItem('token', token);
        localStorage.setItem('doctor', JSON.stringify(doctor));
        localStorage.removeItem('user');
    }

    // ── Patient Login ────────────────────────────────────────────────────────────

    async function patientLogin(e) {
        e.preventDefault();
        hideError('loginError');

        const username = document.getElementById('username')?.value.trim();
        const password = document.getElementById('password')?.value;

        if (!username || !password) {
            showError('loginError', 'Please enter both username and password.');
            return;
        }

        setLoading('loginBtn', true);

        try {
            const res = await fetch(`${API_BASE}/login/patient`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password }),
            });
            const data = await res.json();

            if (data.success && data.token) {
                storePatientSession(data.token, data.user);
                window.location.replace('patient-dashboard.html');
            } else {
                showError('loginError', data.error || 'Invalid username or password.');
            }
        } catch (err) {
            showError('loginError', 'Could not reach the server. Please try again.');
        } finally {
            setLoading('loginBtn', false);
        }
    }

    // ── Doctor Login ─────────────────────────────────────────────────────────────

    async function doctorLogin(e) {
        e.preventDefault();
        hideError('loginError');

        const username = document.getElementById('username')?.value.trim();
        const password = document.getElementById('password')?.value;

        if (!username || !password) {
            showError('loginError', 'Please enter both username and password.');
            return;
        }

        setLoading('loginBtn', true);

        try {
            const res = await fetch(`${API_BASE}/login/doctor`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password }),
            });
            const data = await res.json();

            if (data.success && data.token) {
                storeDoctorSession(data.token, data.doctor);
                window.location.replace('doctor-dashboard.html');
            } else {
                showError('loginError', data.error || 'Invalid username or password.');
            }
        } catch (err) {
            showError('loginError', 'Could not reach the server. Please try again.');
        } finally {
            setLoading('loginBtn', false);
        }
    }

    // ── Patient Registration ─────────────────────────────────────────────────────

    async function patientRegister(e) {
        e.preventDefault();
        hideError('registerError');
        hideError('registerSuccess');

        const full_name = document.getElementById('full_name')?.value.trim();
        const username  = document.getElementById('username')?.value.trim();
        const email     = document.getElementById('email')?.value.trim();
        const phone     = document.getElementById('phone')?.value.trim() || '';
        const gender    = document.getElementById('gender')?.value || '';
        const password  = document.getElementById('password')?.value;
        const confirm   = document.getElementById('confirm_password')?.value;

        if (!full_name || !username || !email || !password) {
            showError('registerError', 'Please fill in all required fields.');
            return;
        }

        if (password !== confirm) {
            showError('registerError', 'Passwords do not match.');
            return;
        }

        if (password.length < 8) {
            showError('registerError', 'Password must be at least 8 characters.');
            return;
        }

        setLoading('registerBtn', true);

        try {
            const res = await fetch(`${API_BASE}/register`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ full_name, username, email, password, phone, gender }),
            });
            const data = await res.json();

            if (data.success) {
                const successEl = document.getElementById('registerSuccess');
                if (successEl) {
                    successEl.textContent = 'Registration successful! Redirecting to login…';
                    successEl.classList.remove('d-none');
                    successEl.style.display = 'block';
                }
                setTimeout(() => window.location.replace('patient-login.html'), 1800);
            } else {
                showError('registerError', data.error || 'Registration failed. Please try again.');
            }
        } catch (err) {
            showError('registerError', 'Could not reach the server. Please try again.');
        } finally {
            setLoading('registerBtn', false);
        }
    }

    // ── Auto-bind on DOMContentLoaded ────────────────────────────────────────────

    document.addEventListener('DOMContentLoaded', () => {
        const patientForm  = document.getElementById('patientLoginForm');
        const doctorForm   = document.getElementById('doctorLoginForm');
        const registerForm = document.getElementById('registerForm');

        if (patientForm)  patientForm.addEventListener('submit', patientLogin);
        if (doctorForm)   doctorForm.addEventListener('submit', doctorLogin);
        if (registerForm) registerForm.addEventListener('submit', patientRegister);

        // Store button labels for reset after loading
        ['loginBtn', 'registerBtn'].forEach(id => {
            const btn = document.getElementById(id);
            if (btn) btn.dataset.label = btn.innerHTML;
        });

        // Redirect if already logged in
        if (patientForm && window.AarogyaAuth) {
            AarogyaAuth.redirectIfPatientLoggedIn();
        }
        if (doctorForm && window.AarogyaAuth) {
            AarogyaAuth.redirectIfDoctorLoggedIn();
        }
    });

    // Expose globally
    window.AarogyaAuthForms = { patientLogin, doctorLogin, patientRegister };

})();
