/**
 * doctor-recommendations.js
 * Loads and renders AI-ranked doctor recommendations after a prediction.
 * Usage: call showRecommendations('diabetes' | 'heart' | 'liver' | 'kidney')
 */

async function showRecommendations(disease) {
  const container = document.getElementById('recommendedDoctors');
  if (!container) return;

  container.style.display = 'block';
  document.getElementById('recDoctorList').innerHTML = `
    <div class="text-center py-3">
      <div class="spinner-border text-primary" role="status"></div>
      <p class="mt-2 text-muted">Finding best doctors for you…</p>
    </div>`;

  try {
    const res  = await fetch(`${window.location.origin}/api/recommend-doctors?disease=${disease}&limit=3`);
    const json = await res.json();

    if (!json.success || !json.doctors.length) {
      document.getElementById('recDoctorList').innerHTML =
        `<p class="text-muted text-center">No specialist doctors found at this time.</p>`;
      return;
    }

    document.getElementById('recDoctorList').innerHTML = json.doctors.map((d, i) => {
      const loadColor  = d.weekly_appointments <= 2 ? '#22c55e' : d.weekly_appointments <= 5 ? '#f59e0b' : '#ef4444';
      const loadLabel  = d.weekly_appointments <= 2 ? 'Low load'  : d.weekly_appointments <= 5 ? 'Moderate' : 'Busy';
      const medal      = ['🥇','🥈','🥉'][i] || '';
      return `
        <div class="rec-card" onclick="prefillDoctor('${d.full_name.replace(/'/g,"\\'")}')">
          <div class="rec-rank">${medal}</div>
          <div class="rec-info">
            <div class="rec-name">Dr. ${d.full_name}</div>
            <div class="rec-spec">${d.specialization}${d.qualification ? ' · ' + d.qualification : ''}</div>
            <div class="rec-meta">
              <span class="rec-exp"><i class="fas fa-briefcase-medical"></i> ${d.experience_years || '—'} yrs exp</span>
              <span class="rec-load" style="color:${loadColor}">
                <i class="fas fa-calendar-check"></i> ${d.weekly_appointments} appts/wk · ${loadLabel}
              </span>
            </div>
          </div>
          <button class="rec-book-btn">
            Book <i class="fas fa-arrow-right"></i>
          </button>
        </div>`;
    }).join('');
  } catch (e) {
    document.getElementById('recDoctorList').innerHTML =
      `<p class="text-muted text-center">Could not load recommendations.</p>`;
  }
}

function prefillDoctor(doctorName) {
  // Try to find the doctor select and pre-select this doctor
  const selects = document.querySelectorAll('#doctorSelect, #doctor_name, select[name="doctor"]');
  selects.forEach(sel => {
    Array.from(sel.options).forEach(opt => {
      if (opt.text.includes(doctorName) || opt.value.includes(doctorName)) {
        sel.value = opt.value;
        sel.dispatchEvent(new Event('change'));
      }
    });
  });
  // Scroll to booking form
  const form = document.getElementById('appointmentSection') || document.querySelector('.booking-section, .appointment-form');
  if (form) form.scrollIntoView({ behavior: 'smooth', block: 'start' });
}
