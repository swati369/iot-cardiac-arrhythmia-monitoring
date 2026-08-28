// Real-time data updates for dashboard
function updateRealTimeData() {
    if (window.location.pathname === '/dashboard') {
        fetch('/api/health_data')
            .then(response => response.json())
            .then(data => {
                if (!data.error) {
                    // Update real-time data display
                    console.log('Real-time data:', data);
                }
            })
            .catch(error => console.error('Error fetching real-time data:', error));
    }
}

// Update every 30 seconds
setInterval(updateRealTimeData, 30000);

// Form validation
document.addEventListener('DOMContentLoaded', function() {
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const inputs = this.querySelectorAll('input[required], select[required]');
            let valid = true;
            
            inputs.forEach(input => {
                if (!input.value.trim()) {
                    valid = false;
                    input.classList.add('is-invalid');
                } else {
                    input.classList.remove('is-invalid');
                }
            });
            
            if (!valid) {
                e.preventDefault();
                alert('Please fill in all required fields.');
            }
        });
    });
});