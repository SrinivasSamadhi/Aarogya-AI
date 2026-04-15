/**
 * auth-guard.js – AarogyaAI shared authentication & authorization utilities
 *
 * Usage:
 *   requirePatient()  – call at top of patient-only pages
 *   requireDoctor()   – call at top of doctor-only pages
 *   getAuthHeaders()  – returns { Authorization: 'Bearer <token>' } for fetch calls
 *   logout()          – clears storage and redirects to login
 *   getUser()         – returns parsed user/doctor object from localStorage
 *   isTokenExpired()  – returns true if JWT exp claim is past
 */

(function () {
    'use strict';

    // ── Helpers ─────────────────────────────────────────────────────────────────

    function _parseJwt(token) {
        try {
            const base64 = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
            return JSON.parse(atob(base64));
        } catch (_) {
            return null;
        }
    }

    function isTokenExpired(token) {
        const payload = _parseJwt(token);
        if (!payload || !payload.exp) return true;
        return Date.now() / 1000 >= payload.exp;
    }

    function getAuthHeaders() {
        const token = localStorage.getItem('token');
        return token ? { 'Authorization': 'Bearer ' + token } : {};
    }

    function getUser() {
        try {
            return JSON.parse(localStorage.getItem('user') || localStorage.getItem('doctor') || 'null');
        } catch (_) {
            return null;
        }
    }

    function logout() {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        localStorage.removeItem('doctor');
        window.location.replace('patient-login.html');
    }

    function doctorLogout() {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        localStorage.removeItem('doctor');
        window.location.replace('doctor-login.html');
    }

    // ── Guards ───────────────────────────────────────────────────────────────────

    /**
     * Require a valid, non-expired patient token.
     * Redirects to patient-login.html if check fails.
     * Returns the user object if valid.
     */
    function requirePatient() {
        const token = localStorage.getItem('token');
        if (!token || isTokenExpired(token)) {
            localStorage.removeItem('token');
            localStorage.removeItem('user');
            window.location.replace('patient-login.html');
            return null;
        }

        const payload = _parseJwt(token);
        if (!payload || payload.role !== 'patient') {
            window.location.replace('patient-login.html');
            return null;
        }

        return getUser();
    }

    /**
     * Require a valid, non-expired doctor token.
     * Redirects to doctor-login.html if check fails.
     * Returns the doctor object if valid.
     */
    function requireDoctor() {
        const token = localStorage.getItem('token');
        if (!token || isTokenExpired(token)) {
            localStorage.removeItem('token');
            localStorage.removeItem('doctor');
            window.location.replace('doctor-login.html');
            return null;
        }

        const payload = _parseJwt(token);
        if (!payload || payload.role !== 'doctor') {
            window.location.replace('doctor-login.html');
            return null;
        }

        return getUser();
    }

    /**
     * Redirect already-logged-in patients away from login/register pages.
     * Call this on patient-login.html and patient-register.html.
     */
    function redirectIfPatientLoggedIn() {
        const token = localStorage.getItem('token');
        if (!token || isTokenExpired(token)) return;
        const payload = _parseJwt(token);
        if (payload && payload.role === 'patient') {
            window.location.replace('patient-dashboard.html');
        }
    }

    /**
     * Redirect already-logged-in doctors away from login page.
     * Call this on doctor-login.html.
     */
    function redirectIfDoctorLoggedIn() {
        const token = localStorage.getItem('token');
        if (!token || isTokenExpired(token)) return;
        const payload = _parseJwt(token);
        if (payload && payload.role === 'doctor') {
            window.location.replace('doctor-dashboard.html');
        }
    }

    // ── Expose globally ──────────────────────────────────────────────────────────
    window.AarogyaAuth = {
        requirePatient,
        requireDoctor,
        redirectIfPatientLoggedIn,
        redirectIfDoctorLoggedIn,
        getAuthHeaders,
        getUser,
        isTokenExpired,
        logout,
        doctorLogout,
    };
})();
