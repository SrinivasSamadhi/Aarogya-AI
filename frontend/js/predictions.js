/**
 * predictions.js – AarogyaAI Shared Prediction Logic
 *
 * Used by diabetes.html, heart.html, liver.html, kidney.html.
 * Exposes:
 *   AarogyaPredictions.submit(disease, formData)  – submit prediction form
 *   AarogyaPredictions.downloadReport(id)         – trigger PDF download
 *   AarogyaPredictions.bookAppointment(opts)      – open booking modal
 */

(function () {
    'use strict';

    const API_BASE = `${window.location.origin}/api`;

    // ── Helpers ──────────────────────────────────────────────────────────────────

    function getToken() {
        return localStorage.getItem('token');
    }

    function authHeaders() {
        return {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${getToken()}`,
        };
    }

    function showResult(containerId, html) {
        const el = document.getElementById(containerId);
        if (el) {
            el.innerHTML = html;
            el.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    }

    function showError(containerId, message) {
        showResult(containerId, `
            <div class="alert alert-danger mt-3">
                <i class="fas fa-exclamation-circle me-2"></i>${message}
            </div>`);
    }

    function confidenceBadge(conf) {
        const pct = (conf * 100).toFixed(1);
        const color = conf >= 0.75 ? '#27ae60' : conf >= 0.5 ? '#f39c12' : '#e74c3c';
        return `<span style="color:${color}; font-weight:700;">${pct}%</span>`;
    }

    function buildResultHTML(disease, data) {
        const isPositive = data.result === 'Positive';
        const statusBg   = isPositive ? '#fff5f5' : '#f0fff4';
        const statusBorder = isPositive ? '#e74c3c' : '#27ae60';
        const statusColor  = isPositive ? '#c0392b' : '#1e8449';
        const icon  = isPositive ? '⚠️' : '✅';
        const label = isPositive ? 'Risk Detected' : 'No Risk Detected';

        const recsHtml = Array.isArray(data.recommendations) && data.recommendations.length
            ? data.recommendations.map(r => `<li><i class="fas fa-check-circle text-success me-2"></i>${r}</li>`).join('')
            : '<li>No specific recommendations available.</li>';

        return `
        <div class="card border-0 shadow-sm mt-4" style="border-radius:16px; overflow:hidden;">
          <!-- Result Banner -->
          <div style="background:${statusBg}; border-left:5px solid ${statusBorder}; padding:1.5rem 2rem;">
            <div class="d-flex align-items-center justify-content-between flex-wrap gap-3">
              <div>
                <h4 style="color:${statusColor}; font-weight:700; margin:0;">${icon} ${label}</h4>
                <p class="mb-0 mt-1" style="color:#555;">
                  Disease: <strong>${disease.charAt(0).toUpperCase() + disease.slice(1)}</strong>
                  &nbsp;|&nbsp; Confidence: ${confidenceBadge(data.confidence)}
                </p>
              </div>
              <div class="d-flex gap-2 flex-wrap">
                ${data.prediction_id ? `
                <button id="downloadReportBtn" class="btn btn-sm btn-outline-secondary" onclick="AarogyaPredictions.downloadReport(${data.prediction_id})">
                  <i class="fas fa-file-pdf me-1"></i> Download Report
                </button>` : ''}
                <button class="btn btn-sm btn-primary" onclick="AarogyaPredictions.openBookingModal('${disease}')">
                  <i class="fas fa-calendar-plus me-1"></i> Book Appointment
                </button>
              </div>
            </div>
          </div>

          <!-- Recommendations -->
          <div class="card-body p-4">
            <h5 class="mb-3" style="color:#2c3e50;"><i class="fas fa-lightbulb me-2 text-warning"></i>Health Recommendations</h5>
            <ul class="list-unstyled" style="line-height:2;">${recsHtml}</ul>
          </div>
        </div>

        <!-- Booking Modal -->
        ${_bookingModal()}`;
    }

    function _bookingModal() {
        return `
        <div class="modal fade" id="bookingModal" tabindex="-1" aria-hidden="true">
          <div class="modal-dialog modal-dialog-centered">
            <div class="modal-content" style="border-radius:16px;">
              <div class="modal-header border-0 pb-0">
                <h5 class="modal-title"><i class="fas fa-calendar-plus me-2 text-primary"></i>Book Appointment</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
              </div>
              <div class="modal-body">
                <div id="doctorsList" class="mb-3">
                  <div class="text-center py-3"><div class="spinner-border text-primary"></div></div>
                </div>
                <div id="bookingForm" class="d-none">
                  <input type="hidden" id="booking_doctor_name" />
                  <input type="hidden" id="booking_specialization" />
                  <div class="mb-3">
                    <label class="form-label fw-semibold">Selected Doctor</label>
                    <p id="selectedDoctorDisplay" class="text-primary fw-bold"></p>
                  </div>
                  <div class="mb-3">
                    <label for="appointmentDate" class="form-label fw-semibold">Preferred Date</label>
                    <input type="date" class="form-control" id="appointmentDate" min="${new Date().toISOString().split('T')[0]}" required />
                  </div>
                  <div class="mb-3">
                    <label for="appointmentTime" class="form-label fw-semibold">Preferred Time</label>
                    <input type="time" class="form-control" id="appointmentTime" required />
                  </div>
                  <div class="mb-3">
                    <label for="appointmentNotes" class="form-label fw-semibold">Notes (optional)</label>
                    <textarea class="form-control" id="appointmentNotes" rows="2" placeholder="Any additional information…"></textarea>
                  </div>
                  <div id="bookingError" class="alert alert-danger d-none"></div>
                  <div id="bookingSuccess" class="alert alert-success d-none"></div>
                  <button class="btn btn-primary w-100" id="confirmBookingBtn" onclick="AarogyaPredictions._confirmBooking()">
                    <i class="fas fa-check me-2"></i>Confirm Appointment
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>`;
    }

    // ── Booking Helpers ──────────────────────────────────────────────────────────

    let _currentDisease   = '';
    let _currentPredId    = null;

    async function openBookingModal(disease) {
        _currentDisease = disease;

        // Ensure modal exists (result container must be rendered already)
        const modalEl = document.getElementById('bookingModal');
        if (!modalEl) { alert('Please run a prediction first.'); return; }

        // Reset
        document.getElementById('bookingForm').classList.add('d-none');
        document.getElementById('doctorsList').innerHTML =
            '<div class="text-center py-3"><div class="spinner-border text-primary"></div></div>';

        const modal = new bootstrap.Modal(modalEl);
        modal.show();

        // Load recommended doctors
        try {
            const res  = await fetch(`${API_BASE}/recommend-doctors?disease=${disease}&limit=4`);
            const data = await res.json();

            if (!data.success || !data.doctors.length) {
                document.getElementById('doctorsList').innerHTML =
                    '<p class="text-muted text-center">No doctors available for this specialization.</p>';
                return;
            }

            document.getElementById('doctorsList').innerHTML = `
                <p class="text-muted mb-2">Select a doctor to book with:</p>
                <div class="d-flex flex-column gap-2">
                  ${data.doctors.map(d => `
                    <button class="btn btn-outline-primary text-start" onclick="AarogyaPredictions._selectDoctor('${d.full_name}', '${d.specialization}')">
                      <strong>${d.full_name}</strong><br>
                      <small class="text-muted">${d.specialization}</small>
                    </button>`).join('')}
                </div>`;
        } catch {
            document.getElementById('doctorsList').innerHTML =
                '<p class="text-danger text-center">Failed to load doctors. Please try again.</p>';
        }
    }

    function _selectDoctor(name, spec) {
        document.getElementById('booking_doctor_name').value = name;
        document.getElementById('booking_specialization').value = spec;
        document.getElementById('selectedDoctorDisplay').textContent = `${name} — ${spec}`;
        document.getElementById('bookingForm').classList.remove('d-none');
        document.getElementById('doctorsList').classList.add('d-none');
    }

    async function _confirmBooking() {
        const doctorName      = document.getElementById('booking_doctor_name').value;
        const specialization  = document.getElementById('booking_specialization').value;
        const date            = document.getElementById('appointmentDate').value;
        const time            = document.getElementById('appointmentTime').value;
        const notes           = document.getElementById('appointmentNotes')?.value || '';
        const errEl           = document.getElementById('bookingError');
        const okEl            = document.getElementById('bookingSuccess');
        const btn             = document.getElementById('confirmBookingBtn');

        errEl.classList.add('d-none');
        okEl.classList.add('d-none');

        if (!date || !time) {
            errEl.textContent = 'Please select a date and time.';
            errEl.classList.remove('d-none');
            return;
        }

        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Booking…';

        try {
            const res = await fetch(`${API_BASE}/appointments`, {
                method: 'POST',
                headers: authHeaders(),
                body: JSON.stringify({
                    doctor_name: doctorName,
                    specialization,
                    appointment_date: date,
                    appointment_time: time,
                    notes,
                    prediction_id: _currentPredId,
                }),
            });
            const data = await res.json();

            if (data.success) {
                okEl.innerHTML = '<i class="fas fa-check-circle me-2"></i>Appointment booked! The doctor will confirm shortly.';
                okEl.classList.remove('d-none');
                btn.innerHTML = '<i class="fas fa-check me-2"></i>Booked!';
            } else {
                errEl.textContent = data.error || 'Failed to book appointment.';
                errEl.classList.remove('d-none');
                btn.disabled = false;
                btn.innerHTML = '<i class="fas fa-check me-2"></i>Confirm Appointment';
            }
        } catch {
            errEl.textContent = 'Server error. Please try again.';
            errEl.classList.remove('d-none');
            btn.disabled = false;
            btn.innerHTML = '<i class="fas fa-check me-2"></i>Confirm Appointment';
        }
    }

    // ── Download Report ──────────────────────────────────────────────────────────

    function downloadReport(predictionId) {
        const token = getToken();
        if (!token) { alert('Please log in first.'); return; }

        const btn = document.getElementById('downloadReportBtn');
        if (btn) { btn.disabled = true; btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Generating…'; }

        fetch(`${API_BASE}/predictions/${predictionId}/report`, {
            headers: { 'Authorization': `Bearer ${token}` },
        })
        .then(res => {
            if (!res.ok) throw new Error('Failed to generate report');
            return res.blob();
        })
        .then(blob => {
            const url  = URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href  = url;
            link.download = `AarogyaAI_report_${predictionId}.pdf`;
            link.click();
            URL.revokeObjectURL(url);
            if (btn) { btn.disabled = false; btn.innerHTML = '<i class="fas fa-file-pdf me-1"></i> Download Report'; }
        })
        .catch(err => {
            alert('Failed to download report. Please try again.');
            if (btn) { btn.disabled = false; btn.innerHTML = '<i class="fas fa-file-pdf me-1"></i> Download Report'; }
        });
    }

    // ── Main Prediction Submit ────────────────────────────────────────────────────

    async function submit(disease, formData, resultContainerId = 'resultContainer') {
        const token = getToken();
        if (!token) {
            showError(resultContainerId, 'You are not logged in. Please <a href="patient-login.html">log in</a> first.');
            return;
        }

        const resultContainer = document.getElementById(resultContainerId);
        if (resultContainer) {
            resultContainer.innerHTML = `
                <div class="text-center py-4">
                    <div class="spinner-border text-primary"></div>
                    <p class="mt-2 text-muted">Analyzing your data…</p>
                </div>`;
        }

        try {
            const res = await fetch(`${API_BASE}/predict/${disease}`, {
                method: 'POST',
                headers: authHeaders(),
                body: JSON.stringify(formData),
            });
            const data = await res.json();

            if (!res.ok || data.error) {
                showError(resultContainerId, data.error || 'Prediction failed. Please try again.');
                return;
            }

            _currentPredId = data.prediction_id || null;
            showResult(resultContainerId, buildResultHTML(disease, data));

        } catch (err) {
            showError(resultContainerId, 'Could not reach the server. Please make sure the backend is running.');
        }
    }

    // ── Expose globally ──────────────────────────────────────────────────────────
    window.AarogyaPredictions = {
        submit,
        downloadReport,
        openBookingModal,
        _selectDoctor,
        _confirmBooking,
    };

})();
