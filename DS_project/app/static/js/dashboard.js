// Dashboard Operations and File Parsing Manager
document.addEventListener("DOMContentLoaded", () => {
    const analyzeForm = document.getElementById("analyze-form");
    const fileInput = document.getElementById("contract-file");
    const rawTextInput = document.getElementById("contract-raw-text");
    const analyzeBtn = document.getElementById("analyze-btn");
    const analysisResults = document.getElementById("analysis-results");
    
    if (analyzeForm) {
        analyzeForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            
            // Set loading state
            analyzeBtn.disabled = true;
            analyzeBtn.innerHTML = `<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Processing NLP Analysis...`;
            analysisResults.classList.add("d-none");
            
            const formData = new FormData();
            if (fileInput.files.length > 0) {
                formData.append("file", fileInput.files[0]);
            } else if (rawTextInput.value.trim()) {
                formData.append("text", rawTextInput.value);
            } else {
                alert("Please upload a contract file or paste legal text first.");
                analyzeBtn.disabled = false;
                analyzeBtn.innerHTML = "Analyze Document";
                return;
            }
            
            try {
                const response = await fetch("/api/document/analyze", {
                    method: "POST",
                    body: formData
                });
                
                if (!response.ok) throw new Error("Analysis failed. Please check file format.");
                
                const data = await response.json();
                
                // Render Extracted Entities
                document.getElementById("res-ml-class").textContent = data.classification.ml_model_prediction;
                document.getElementById("res-dl-class").textContent = data.classification.dl_model_prediction;
                document.getElementById("res-party-a").textContent = data.entities.party_a;
                document.getElementById("res-party-b").textContent = data.entities.party_b;
                document.getElementById("res-duration").textContent = data.entities.duration;
                document.getElementById("res-date").textContent = data.entities.start_date;
                document.getElementById("res-address").textContent = data.entities.address;
                document.getElementById("res-summary").textContent = data.summary;
                
                // Show prefills button handler
                const prefillBtn = document.getElementById("prefill-wizard-btn");
                if (prefillBtn) {
                    prefillBtn.onclick = () => {
                        const params = new URLSearchParams({
                            agreement_type: data.classification.final_consensus,
                            party_a: data.entities.party_a,
                            party_b: data.entities.party_b,
                            duration: data.entities.duration,
                            start_date: data.entities.start_date,
                            address_a: data.entities.address
                        });
                        window.location.href = `/document/generate?${params.toString()}`;
                    };
                }
                
                analysisResults.classList.remove("d-none");
                analysisResults.scrollIntoView({ behavior: "smooth" });
                
            } catch (err) {
                alert(`Error: ${err.message}`);
            } finally {
                analyzeBtn.disabled = false;
                analyzeBtn.innerHTML = "Analyze Document";
            }
        });
    }
});
