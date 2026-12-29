document.addEventListener("DOMContentLoaded", () => {
    // --- 1. Premium ATS Score Animation ---
    const updateDashboard = (score, alerts) => {
        const scoreText = document.getElementById("score-text");
        const progressCircle = document.querySelector(".gauge-progress");
        const alertList = document.querySelector('.alerts-list');
        
        // Update Score Text
        scoreText.innerText = score;
        
        // Update Gauge
        const radius = progressCircle.r.baseVal.value;
        const circumference = radius * 2 * Math.PI;
        const offset = circumference - (score / 100) * circumference;
        progressCircle.style.strokeDashoffset = offset;

        // Update Alerts Dynamically
        if(alertList) {
            alertList.innerHTML = alerts.map(alert => `
                <div class="alert-item ${alert.type}">
                    <i class="fas fa-exclamation-triangle icon"></i>
                    <span>${alert.message}</span>
                </div>
            `).join('');
        }
    };

    // --- 2. Typewriter Effect (Welcome Note) ---
    const textElement = document.getElementById("typewriter");
    if (textElement) {
        const phrases = ["Ready to Accelerate Your Career?", "Unlock Your Professional Potential.", "Precision ATS Analysis."];
        let phraseIndex = 0, charIndex = 0, isDeleting = false;
        function type() {
            textElement.innerText = isDeleting ? phrases[phraseIndex].substring(0, charIndex - 1) : phrases[phraseIndex].substring(0, charIndex + 1);
            charIndex = isDeleting ? charIndex - 1 : charIndex + 1;
            let typeSpeed = isDeleting ? 50 : 100;
            if (!isDeleting && charIndex === phrases[phraseIndex].length) { typeSpeed = 2000; isDeleting = true; } 
            else if (isDeleting && charIndex === 0) { isDeleting = false; phraseIndex = (phraseIndex + 1) % phrases.length; }
            setTimeout(type, typeSpeed);
        }
        type();
    }

    // --- 3. Backend Integration (FastAPI Connection) ---
    const triggerUpload = document.getElementById('trigger-upload');
    const btnUploadFirst = document.getElementById('btn-upload-first');
    const pipelineLoader = document.getElementById('pipelineLoader');
    const welcomeState = document.getElementById('welcome-state');
    const dashboardData = document.getElementById('dashboard-data');

    const runPipeline = async () => {
        pipelineLoader.style.display = 'flex';
        
        try {
            // FastAPI se data fetch karna
            const response = await fetch('http://127.0.0.1:8000/api/analyze', {
                method: 'POST'
            });
            const data = await response.json();

            // UI Update Logic
            setTimeout(() => {
                welcomeState.style.display = 'none';
                dashboardData.style.display = 'block';
                updateDashboard(data.score, data.alerts);
                pipelineLoader.style.display = 'none';
                localStorage.setItem('user_has_history', 'true');
            }, 4000); // 4 seconds simulator delay

        } catch (error) {
            console.error("Backend Error:", error);
            alert("Backend connect nahi ho raha. Check karein FastAPI chal raha hai?");
            pipelineLoader.style.display = 'none';
        }
    };

    if(triggerUpload) triggerUpload.addEventListener('click', runPipeline);
    if(btnUploadFirst) btnUploadFirst.addEventListener('click', runPipeline);

    // Initial Check
    if (localStorage.getItem('user_has_history')) {
        welcomeState.style.display = 'none';
        dashboardData.style.display = 'block';
    }

    // --- 4. AI Copilot Drawer Logic ---
    const openChatBtn = document.getElementById('openChatBtn');
    const sidebarChatBtn = document.getElementById('sidebarChatBtn');
    const aiDrawer = document.getElementById('aiDrawer');
    const closeChatBtn = document.getElementById('closeChatBtn');

    const openDrawer = (e) => { if(e) e.preventDefault(); aiDrawer.classList.add('open'); };
    openChatBtn.addEventListener('click', openDrawer);
    if(sidebarChatBtn) sidebarChatBtn.addEventListener('click', openDrawer);
    closeChatBtn.addEventListener('click', () => aiDrawer.classList.remove('open'));
});