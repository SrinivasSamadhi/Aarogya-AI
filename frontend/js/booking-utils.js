// Shared JavaScript Utilities for AarogyaAI
const API_URL = `${window.location.origin}/api`;

// Helper function to format time in 12-hour format
function formatTime12Hour(time24) {
    const [hours, minutes] = time24.split(':');
    const hour = parseInt(hours);
    const ampm = hour >= 12 ? 'PM' : 'AM';
    const hour12 = hour % 12 || 12;
    return `${hour12}:${minutes} ${ampm}`;
}

// Load available slots for a doctor on a specific date
async function loadAvailableSlots(doctorId, selectedDate, timeSelectElement) {
    if (!doctorId || !selectedDate) {
        timeSelectElement.innerHTML = '<option value="">Select Time</option>';
        timeSelectElement.disabled = true;
        return;
    }
    
    timeSelectElement.innerHTML = '<option value="">Loading slots...</option>';
    timeSelectElement.disabled = true;
    
    try {
        const response = await fetch(`${API_URL}/doctor/${doctorId}/available-slots?date=${selectedDate}`);
        const data = await response.json();
        
        if (data.success && data.available_slots &&  data.available_slots.length > 0) {
            timeSelectElement.innerHTML = '<option value="">Select Available Time</option>';
            
            data.available_slots.forEach(slot => {
                const option = document.createElement('option');
                option.value = slot.time;
                option.textContent = `${formatTime12Hour(slot.time)} (${slot.available_spots} ${slot.available_spots === 1 ? 'slot' : 'slots'} available)`;
                timeSelectElement.appendChild(option);
            });
            
            timeSelectElement.disabled = false;
        } else {
            timeSelectElement.innerHTML = '<option value="">No slots available for this date</option>';
            timeSelectElement.disabled = true;
        }
    } catch (error) {
        console.error('Error loading slots:', error);
        timeSelectElement.innerHTML = '<option value="">Error loading slots</option>';
        timeSelectElement.disabled = true;
    }
}

// Load doctors from API and populate select element
async function loadDoctors(selectElement, specialization = null) {
    try {
        const response = await fetch(`${API_URL}/doctors`);
        const data =  await response.json();
        
        if (data.success && data.doctors) {
            selectElement.innerHTML = '<option value="">Select Doctor</option>';
            
            const filteredDoctors = specialization 
                ? data.doctors.filter(d => d.specialization && d.specialization.toLowerCase().includes(specialization.toLowerCase()))
                : data.doctors;
            
            filteredDoctors.forEach(doctor => {
                const option = document.createElement('option');
                option.value = doctor.id;
                option.dataset.doctorName = doctor.full_name;
                option.dataset.specialization = doctor.specialization;
                option.textContent = `${doctor.full_name} - ${doctor.specialization}`;
                selectElement.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Error loading doctors:', error);
    }
}
