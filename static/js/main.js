// Main JavaScript file for AI Resume Assistant

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        if (!alert.classList.contains('alert-permanent')) {
            setTimeout(() => {
                const bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            }, 5000);
        }
    });

    // Form validation
    const forms = document.querySelectorAll('.needs-validation');
    Array.prototype.slice.call(forms).forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });

    // Loading states for buttons
    const submitButtons = document.querySelectorAll('button[type="submit"], .btn-submit');
    submitButtons.forEach(button => {
        button.addEventListener('click', function() {
            if (this.form && this.form.checkValidity()) {
                this.innerHTML = '<span class="loading-spinner me-2"></span>Processing...';
                this.disabled = true;
            }
        });
    });

    // File upload preview
    const fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(input => {
        input.addEventListener('change', function() {
            const file = this.files[0];
            if (file) {
                const fileName = file.name;
                const fileSize = (file.size / 1024 / 1024).toFixed(2) + ' MB';

                // Update file info display
                const fileInfo = this.parentNode.querySelector('.file-info');
                if (fileInfo) {
                    fileInfo.innerHTML = `
                        <small class="text-muted">
                            <i class="fas fa-file me-1"></i>${fileName} (${fileSize})
                        </small>
                    `;
                }

                // Validate file type
                const allowedTypes = ['application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
                if (!allowedTypes.includes(file.type)) {
                    showAlert('Please select a valid PDF or Word document.', 'warning');
                    this.value = '';
                }

                // Validate file size (16MB max)
                if (file.size > 16 * 1024 * 1024) {
                    showAlert('File size must be less than 16MB.', 'warning');
                    this.value = '';
                }
            }
        });
    });

    // Copy to clipboard functionality
    const copyButtons = document.querySelectorAll('.copy-btn');
    copyButtons.forEach(button => {
        button.addEventListener('click', function() {
            const textToCopy = this.dataset.clipboardText || this.previousElementSibling.textContent;
            navigator.clipboard.writeText(textToCopy).then(() => {
                const originalText = this.innerHTML;
                this.innerHTML = '<i class="fas fa-check me-1"></i>Copied!';
                this.classList.add('btn-success');
                this.classList.remove('btn-outline-secondary');

                setTimeout(() => {
                    this.innerHTML = originalText;
                    this.classList.remove('btn-success');
                    this.classList.add('btn-outline-secondary');
                }, 2000);
            });
        });
    });

    // Referral link copy
    const referralLinkInput = document.getElementById('referralLink');
    if (referralLinkInput) {
        const copyBtn = document.getElementById('copyReferralLink');
        if (copyBtn) {
            copyBtn.addEventListener('click', function() {
                referralLinkInput.select();
                document.execCommand('copy');
                showAlert('Referral link copied to clipboard!', 'success');
            });
        }
    }

    // Job application status updates
    const statusSelects = document.querySelectorAll('.job-status-select');
    statusSelects.forEach(select => {
        select.addEventListener('change', function() {
            const jobId = this.dataset.jobId;
            const newStatus = this.value;

            updateJobStatus(jobId, newStatus);
        });
    });

    // Delete job confirmation
    const deleteButtons = document.querySelectorAll('.delete-job-btn');
    deleteButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const jobId = this.dataset.jobId;
            const jobTitle = this.dataset.jobTitle;

            if (confirm(`Are you sure you want to delete the application for "${jobTitle}"?`)) {
                deleteJobApplication(jobId);
            }
        });
    });

    // Payment method selection
    const paymentMethods = document.querySelectorAll('input[name="payment_method"]');
    paymentMethods.forEach(method => {
        method.addEventListener('change', function() {
            const paymentForms = document.querySelectorAll('.payment-form');
            paymentForms.forEach(form => form.style.display = 'none');

            const selectedForm = document.getElementById(`${this.value}-form`);
            if (selectedForm) {
                selectedForm.style.display = 'block';
            }
        });
    });

    // Analytics chart initialization
    initializeCharts();

    // Real-time search
    const searchInputs = document.querySelectorAll('.search-input');
    searchInputs.forEach(input => {
        input.addEventListener('input', function() {
            const query = this.value.toLowerCase();
            const items = this.closest('.search-container').querySelectorAll('.search-item');

            items.forEach(item => {
                const text = item.textContent.toLowerCase();
                if (text.includes(query)) {
                    item.style.display = 'block';
                } else {
                    item.style.display = 'none';
                }
            });
        });
    });
});

// Utility functions
function showAlert(message, type = 'info') {
    const alertContainer = document.getElementById('alert-container') || document.body;
    const alertId = 'alert-' + Date.now();

    const alertHTML = `
        <div id="${alertId}" class="alert alert-${type} alert-dismissible fade show position-fixed" style="top: 20px; right: 20px; z-index: 9999; min-width: 300px;">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;

    alertContainer.insertAdjacentHTML('beforeend', alertHTML);

    // Auto-remove after 5 seconds
    setTimeout(() => {
        const alert = document.getElementById(alertId);
        if (alert) {
            alert.remove();
        }
    }, 5000);
}

function updateJobStatus(jobId, status) {
    fetch(`/api/job-applications/${jobId}/status`, {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ status: status })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showAlert('Job status updated successfully!', 'success');
        } else {
            showAlert('Error updating job status.', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showAlert('Error updating job status.', 'error');
    });
}

function deleteJobApplication(jobId) {
    fetch(`/api/job-applications/${jobId}`, {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            location.reload();
        } else {
            showAlert('Error deleting job application.', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showAlert('Error deleting job application.', 'error');
    });
}

function initializeCharts() {
    // This would initialize charts using Chart.js or similar library
    // For now, it's a placeholder
    const chartCanvases = document.querySelectorAll('.chart-canvas');
    chartCanvases.forEach(canvas => {
        // Chart initialization code would go here
        console.log('Chart initialization for:', canvas.id);
    });
}

// Export functions for global use
window.showAlert = showAlert;
window.updateJobStatus = updateJobStatus;
window.deleteJobApplication = deleteJobApplication;