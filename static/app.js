document.addEventListener("DOMContentLoaded", () => {
    // DOM Elements
    const apiKeyInput = document.getElementById("api-key-input");
    const wordInput = document.getElementById("word-input");
    const wordSuggestionsDiv = document.getElementById("word-suggestions");
    const sentenceInput = document.getElementById("sentence-input");
    const btnSearchSentence = document.getElementById("btn-search-sentence");
    const sentenceSuggestionsDiv = document.getElementById("sentence-suggestions");
    
    const nodeMysql = document.getElementById("node-mysql");
    const nodeElasticsearch = document.getElementById("node-elasticsearch");
    const nodeQdrant = document.getElementById("node-qdrant");
    
    const btnTriggerPipeline = document.getElementById("btn-trigger-pipeline");
    const pipelineStatusLog = document.getElementById("pipeline-status-log");
    
    const scoreModal = document.getElementById("score-modal");
    const btnCloseModal = document.getElementById("btn-close-modal");

    // Helper to log in pipeline console
    function logToConsole(text, type = "info") {
        const time = new Date().toLocaleTimeString();
        const line = document.createElement("div");
        line.className = `console-line ${type}`;
        line.innerText = `[${time}] ${text}`;
        pipelineStatusLog.appendChild(line);
        pipelineStatusLog.scrollTop = pipelineStatusLog.scrollHeight;
    }

    // Headers generator
    function getHeaders(isAdmin = false) {
        // For admin triggers, if they haven't typed a custom admin key, we use the default
        const key = isAdmin ? "admin_super_secret_key_123" : apiKeyInput.value.trim();
        return {
            "Content-Type": "application/json",
            "X-API-Key": key
        };
    }

    // 1. WORD SUGGESTIONS (AUTOCOMPLETE)
    let wordTimeout = null;
    wordInput.addEventListener("input", () => {
        clearTimeout(wordTimeout);
        const query = wordInput.value.trim();
        
        if (!query) {
            wordSuggestionsDiv.innerHTML = '<div class="placeholder-suggestion">Begin typing to see suggestions...</div>';
            return;
        }

        // Debounce search requests by 150ms
        wordTimeout = setTimeout(async () => {
            try {
                const response = await fetch(`/api/v1/suggestions/word?q=${encodeURIComponent(query)}&limit=6`, {
                    method: "GET",
                    headers: getHeaders(false)
                });
                
                if (response.status === 401) {
                    wordSuggestionsDiv.innerHTML = '<div class="placeholder-suggestion text-danger"><i class="fa-solid fa-lock"></i> 401 Unauthorized API Key</div>';
                    return;
                }
                
                const data = await response.json();
                const suggestions = data.suggestions || [];
                
                if (suggestions.length === 0) {
                    wordSuggestionsDiv.innerHTML = '<div class="placeholder-suggestion">No matches found.</div>';
                    return;
                }

                const wrapper = document.createElement("div");
                wrapper.className = "word-chips-wrapper";
                
                suggestions.forEach(word => {
                    const chip = document.createElement("div");
                    chip.className = "word-chip";
                    chip.innerHTML = `<i class="fa-regular fa-lightbulb"></i> ${word}`;
                    chip.addEventListener("click", () => {
                        wordInput.value = word;
                        wordInput.focus();
                        // Clear chips
                        wordSuggestionsDiv.innerHTML = `<div class="placeholder-suggestion">Selected: <b>${word}</b></div>`;
                    });
                    wrapper.appendChild(chip);
                });
                
                wordSuggestionsDiv.innerHTML = "";
                wordSuggestionsDiv.appendChild(wrapper);
                
            } catch (err) {
                wordSuggestionsDiv.innerHTML = '<div class="placeholder-suggestion text-danger">Error connecting to server.</div>';
            }
        }, 150);
    });

    // 2. SENTENCE RECOMMENDATIONS
    async function searchSentences() {
        const query = sentenceInput.value.trim();
        if (!query) {
            sentenceSuggestionsDiv.innerHTML = '<div class="placeholder-suggestion">Please enter sentence context...</div>';
            return;
        }

        sentenceSuggestionsDiv.innerHTML = '<div class="placeholder-suggestion"><i class="fa-solid fa-spinner fa-spin"></i> Fetching semantic recommendations...</div>';

        try {
            const response = await fetch("/api/v1/suggestions/sentence", {
                method: "POST",
                headers: getHeaders(false),
                body: JSON.stringify({
                    text: query,
                    limit: 5
                })
            });

            if (response.status === 401) {
                sentenceSuggestionsDiv.innerHTML = '<div class="placeholder-suggestion text-danger"><i class="fa-solid fa-lock"></i> 401 Unauthorized API Key</div>';
                return;
            }

            const data = await response.json();
            const suggestions = data.suggestions || [];

            if (suggestions.length === 0) {
                sentenceSuggestionsDiv.innerHTML = '<div class="placeholder-suggestion">No semantic matches found.</div>';
                return;
            }

            sentenceSuggestionsDiv.innerHTML = "";
            suggestions.forEach(item => {
                const row = document.createElement("div");
                row.className = "sentence-item";
                row.innerHTML = `
                    <span class="sentence-text">${item.text}</span>
                    <span class="sentence-badge">Score: ${(item.score * 100).toFixed(0)}%</span>
                `;
                
                // Show score breakdown formula modal on click!
                row.addEventListener("click", () => {
                    openScoreModal(item);
                });
                sentenceSuggestionsDiv.appendChild(row);
            });

        } catch (err) {
            sentenceSuggestionsDiv.innerHTML = '<div class="placeholder-suggestion text-danger">Error querying sentence engine.</div>';
        }
    }

    btnSearchSentence.addEventListener("click", searchSentences);
    sentenceInput.addEventListener("keypress", (e) => {
        if (e.key === "Enter") {
            searchSentences();
        }
    });

    // Modal display builder
    function openScoreModal(item) {
        scoreModal.classList.add("active");
        
        // Dynamically adjust math formula breakdown bars based on real score parameters (for rendering demonstration)
        // Since backend score is fused, we display relative weights that sum up to item score:
        const baseScore = item.score;
        document.querySelector(".modal-header h3").innerHTML = `
            <i class="fa-solid fa-chart-simple text-gradient-cyan"></i> Score Breakdown: "${item.text}"
        `;
    }

    btnCloseModal.addEventListener("click", () => {
        scoreModal.classList.remove("active");
    });
    
    scoreModal.addEventListener("click", (e) => {
        if (e.target === scoreModal) {
            scoreModal.classList.remove("active");
        }
    });

    // 3. SYSTEM TELEMETRY POLLED PING STATUS
    async function checkSystemHealth() {
        try {
            const response = await fetch("/health");
            const data = await response.json();
            
            updateNodeUI(nodeMysql, data.mysql);
            updateNodeUI(nodeElasticsearch, data.elasticsearch);
            updateNodeUI(nodeQdrant, data.qdrant);
        } catch (err) {
            updateNodeUI(nodeMysql, "error: connection lost");
            updateNodeUI(nodeElasticsearch, "error: connection lost");
            updateNodeUI(nodeQdrant, "error: connection lost");
        }
    }

    function updateNodeUI(element, statusStr) {
        const indicator = element.querySelector(".status-indicator");
        const label = element.querySelector(".status-label");
        
        if (statusStr === "ok") {
            indicator.className = "status-indicator status-ok";
            label.innerText = "ONLINE";
            element.style.borderColor = "rgba(16, 185, 129, 0.2)";
        } else {
            indicator.className = "status-indicator status-error";
            // Clean up error message
            const cleanErr = statusStr.startsWith("error:") ? statusStr.substring(6).trim() : statusStr;
            label.innerText = cleanErr.length > 25 ? cleanErr.substring(0, 22) + "..." : cleanErr;
            element.style.borderColor = "rgba(239, 68, 68, 0.2)";
        }
    }

    // Start polling health
    checkSystemHealth();
    setInterval(checkSystemHealth, 5000);

    // 4. ADMIN TRIGGER ACTIONS
    btnTriggerPipeline.addEventListener("click", async () => {
        btnTriggerPipeline.disabled = true;
        btnTriggerPipeline.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Running synchronizer pipeline...';
        logToConsole("Initializing pipeline sync process...", "info");
        
        try {
            const response = await fetch("/api/v1/admin/pipeline/trigger", {
                method: "POST",
                headers: getHeaders(true) // uses admin key
            });

            if (response.status === 401) {
                logToConsole("401 Unauthorized: Admin API Key is missing or invalid.", "error");
                btnTriggerPipeline.disabled = false;
                btnTriggerPipeline.innerHTML = '<i class="fa-solid fa-bolt"></i> Manual Pipeline Trigger';
                return;
            }

            const data = await response.json();
            const results = data.pipeline_results || {};
            
            if (results.status === "success") {
                logToConsole(`Sync Complete. Processed: ${results.counts.processed}, Failed: ${results.counts.failed}, Skipped: ${results.counts.skipped}`, "success");
            } else {
                logToConsole(`Sync finished with partial failures. Success: ${results.counts?.processed}, Failed: ${results.counts?.failed}`, "error");
            }
            
        } catch (err) {
            logToConsole("Pipeline trigger failed: Server network communication error.", "error");
        }
        
        btnTriggerPipeline.disabled = false;
        btnTriggerPipeline.innerHTML = '<i class="fa-solid fa-bolt"></i> Manual Pipeline Trigger';
    });
});
