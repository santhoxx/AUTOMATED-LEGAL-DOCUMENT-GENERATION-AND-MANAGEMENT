// Dynamic Form Wizard Controller for Document Generation
document.addEventListener("DOMContentLoaded", () => {
    const agreementSelect = document.getElementById("agreement_type");
    
    // Form Sections
    const sectionRental = document.getElementById("section-rental");
    const sectionEmployment = document.getElementById("section-employment");
    const sectionService = document.getElementById("section-service");
    
    function toggleSections() {
        if (!agreementSelect) return;
        const selectedValue = agreementSelect.value;
        
        // Hide all custom sections by default
        sectionRental.classList.add("d-none");
        sectionEmployment.classList.add("d-none");
        sectionService.classList.add("d-none");
        
        // Show selected section
        if (selectedValue === "Rental Agreement") {
            sectionRental.classList.remove("d-none");
        } else if (selectedValue === "Employment Contract") {
            sectionEmployment.classList.remove("d-none");
        } else if (selectedValue === "Service Agreement") {
            sectionService.classList.remove("d-none");
        }
    }
    
    if (agreementSelect) {
        agreementSelect.addEventListener("change", toggleSections);
        
        // 1. Prefill values if URL has parameters (redirect from Dashboard Analysis)
        const params = new URLSearchParams(window.location.search);
        if (params.has("agreement_type")) {
            agreementSelect.value = params.get("agreement_type");
            toggleSections();
        }
        
        const fields = ["party_a", "party_b", "duration", "start_date", "address_a"];
        fields.forEach(field => {
            const el = document.getElementById(field);
            if (el && params.has(field)) {
                // If it's a date field and the value is formatted, fix it
                if (field === "start_date") {
                    try {
                        const rawDate = params.get(field);
                        // Convert dates like 'Aug 1, 2026' to YYYY-MM-DD
                        const parsed = new Date(rawDate);
                        if (!isNaN(parsed)) {
                            el.value = parsed.toISOString().split('T')[0];
                            return;
                        }
                    } catch (e) {
                        console.log("Date parsing failed, utilizing raw value");
                    }
                }
                el.value = params.get(field);
            }
        });
        
        // Run toggle on startup
        toggleSections();
    }
});
