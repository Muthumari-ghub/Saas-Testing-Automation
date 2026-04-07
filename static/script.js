document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const folderInput = document.getElementById('folder-input');
    const resultsPanel = document.getElementById('results');
    const loadingState = document.getElementById('loading-state');
    const langChartCtx = document.getElementById('lang-chart').getContext('2d');
    let langChart = null;

    // Interactive radiant effect for drop zone
    dropZone.addEventListener('mousemove', (e) => {
        const rect = dropZone.getBoundingClientRect();
        const x = ((e.clientX - rect.left) / rect.width) * 100;
        const y = ((e.clientY - rect.top) / rect.height) * 100;
        dropZone.style.setProperty('--mouse-x', `${x}%`);
        dropZone.style.setProperty('--mouse-y', `${y}%`);
    });

    // Drag and drop handlers
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drag-over');
    });

    ['dragleave', 'dragend'].forEach(type => {
        dropZone.addEventListener(type, () => {
            dropZone.classList.remove('drag-over');
        });
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drag-over');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileUploads(files);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileUploads(e.target.files);
        }
    });

    folderInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileUploads(e.target.files);
        }
    });

    async function handleFileUploads(files) {
        // Show loading state
        resultsPanel.style.display = 'none';
        loadingState.style.display = 'block';
        loadingState.classList.add('animate-fade-in');

        const formData = new FormData();
        for (let i = 0; i < files.length; i++) {
            // Include path if available (for webkitdirectory)
            const path = files[i].webkitRelativePath || files[i].name;
            formData.append('files', files[i], path);
        }

        try {
            const response = await fetch('/analyze', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Analysis failed');
            }

            const data = await response.json();
            displayResults(data);
        } catch (error) {
            console.error('Analysis error:', error);
            // Use a more premium alert if possible, or just standard for now
            alert('Analysis Error: ' + error.message);
        } finally {
            loadingState.style.display = 'none';
        }
    }

    function displayResults(data) {
        resultsPanel.style.display = 'block';
        
        // Trigger animations for results
        const cards = resultsPanel.querySelectorAll('.card');
        cards.forEach((card, index) => {
            card.style.opacity = '0';
            card.style.transform = 'translateY(20px)';
            card.style.transition = `all 0.6s cubic-bezier(0.22, 1, 0.36, 1) ${index * 0.1}s`;
            
            setTimeout(() => {
                card.style.opacity = '1';
                card.style.transform = 'translateY(0)';
            }, 50);
        });

        // Overview
        document.getElementById('res-project-type').textContent = data.project_overview.project_type;
        document.getElementById('res-total-files').textContent = data.project_overview.total_files_scanned;

        // Languages List
        const langList = document.getElementById('res-languages-list');
        langList.innerHTML = '';

        const langNames = [];
        const langCounts = [];
        const colors = [
            '#6366f1', '#10b981', '#f59e0b', '#ec4899', '#8b5cf6',
            '#06b6d4', '#f97316', '#14b8a6', '#ef4444', '#64748b'
        ];

        data.languages_identified.forEach((lang, index) => {
            langNames.push(lang.language);
            langCounts.push(lang.file_count);

            const percentage = ((lang.file_count / data.project_overview.total_files_scanned) * 100).toFixed(1);
            const div = document.createElement('div');
            div.className = 'language-item-container';
            div.innerHTML = `
                <div class="language-item">
                    <div class="lang-info">
                        <span class="lang-name">${lang.language}</span>
                    </div>
                    <span class="lang-count">${lang.file_count} files (${percentage}%)</span>
                </div>
                <div class="progress-bar-bg">
                    <div class="progress-bar" style="width: 0%; background: linear-gradient(90deg, ${colors[index % colors.length]}, ${colors[index % colors.length]}dd)"></div>
                </div>
            `;
            langList.appendChild(div);
            
            // Animate progress bar
            setTimeout(() => {
                div.querySelector('.progress-bar').style.width = `${percentage}%`;
            }, 100 + (index * 100));
        });

        // Update Chart with Premium Styling
        if (langChart) langChart.destroy();
        
        Chart.defaults.font.family = "'Outfit', sans-serif";
        Chart.defaults.color = '#94a3b8';

        langChart = new Chart(langChartCtx, {
            type: 'doughnut',
            data: {
                labels: langNames,
                datasets: [{
                    data: langCounts,
                    backgroundColor: colors.slice(0, langNames.length),
                    borderColor: 'rgba(15, 23, 42, 0.8)',
                    borderWidth: 2,
                    hoverOffset: 15,
                    borderRadius: 5
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                padding: 20,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            usePointStyle: true,
                            padding: 25,
                            font: {
                                size: 12,
                                weight: '500'
                            }
                        }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(15, 23, 42, 0.9)',
                        titleFont: { size: 14, weight: 'bold' },
                        bodyFont: { size: 13 },
                        padding: 12,
                        cornerRadius: 10,
                        displayColors: true
                    }
                },
                cutout: '75%',
                animation: {
                    delay: 200,
                    duration: 2000,
                    easing: 'easeOutQuart'
                }
            }
        });

        // Frameworks
        const fwList = document.getElementById('res-frameworks-list');
        fwList.innerHTML = '';
        if (data.frameworks_libraries.length > 0) {
            data.frameworks_libraries.forEach((fw, index) => {
                const badge = document.createElement('span');
                badge.className = 'framework-badge';
                badge.title = `Evidence: ${fw.evidence.join(', ')}`;
                badge.textContent = fw.name;
                badge.style.opacity = '0';
                badge.style.transform = 'scale(0.8)';
                badge.style.transition = `all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275) ${0.5 + (index * 0.05)}s`;
                
                fwList.appendChild(badge);
                
                setTimeout(() => {
                    badge.style.opacity = '1';
                    badge.style.transform = 'scale(1)';
                }, 50);
            });
        } else {
            fwList.innerHTML = '<p style="color: #64748b; font-style: italic;">Minimal framework footprints detected.</p>';
        }

        // Observations
        const obsList = document.getElementById('res-observations-list');
        obsList.innerHTML = '';

        const allObs = [
            ...data.observations.missing_common_files.map(m => ({ text: `Standard requirement absent: ${m}`, type: 'warning' })),
            ...data.observations.unusual_patterns.map(p => ({ text: p, type: 'info' }))
        ];

        if (allObs.length > 0) {
            allObs.forEach((obs, index) => {
                const div = document.createElement('div');
                div.className = 'observation-item';
                div.style.opacity = '0';
                div.style.transform = 'translateX(20px)';
                div.style.transition = `all 0.5s ease out ${0.6 + (index * 0.1)}s`;
                
                div.innerHTML = `
                    <div class="observation-icon">
                        <i class="fas ${obs.type === 'warning' ? 'fa-triangle-exclamation' : 'fa-circle-info'}" 
                           style="color: ${obs.type === 'warning' ? '#f59e0b' : '#6366f1'}"></i>
                    </div>
                    <div class="observation-text">${obs.text}</div>
                `;
                obsList.appendChild(div);
                
                setTimeout(() => {
                    div.style.opacity = '1';
                    div.style.transform = 'translateX(0)';
                }, 50);
            });
        } else {
            obsList.innerHTML = '<p style="color: #64748b; font-style: italic;">No anomalous patterns identified.</p>';
        }

        // Scroll to results smoothly
        setTimeout(() => {
            resultsPanel.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }, 100);
    }
});
