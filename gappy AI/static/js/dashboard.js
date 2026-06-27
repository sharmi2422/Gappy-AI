document.addEventListener('DOMContentLoaded', () => {
    // 1. Fetch statistics and initialize charts
    fetch('/api/dashboard-stats')
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                console.error("Error loading dashboard stats API:", data.error);
                return;
            }
            
            // Build Sentiment Chart
            buildSentimentChart(data.sentiment_counts);
            
            // Build Priority Chart
            buildPriorityChart(data.priority_counts);
        })
        .catch(err => {
            console.error("Failed to fetch dashboard stats:", err);
        });

    // 2. Table filters logic
    const filterButtons = document.querySelectorAll('.filter-btn');
    const meetingRows = document.querySelectorAll('.meeting-row');

    filterButtons.forEach(btn => {
        btn.addEventListener('click', (e) => {
            // Toggle active button style
            filterButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            const filterValue = btn.getAttribute('data-filter');

            meetingRows.forEach(row => {
                const priority = row.getAttribute('data-priority');
                const sentiment = row.getAttribute('data-sentiment');

                if (filterValue === 'all') {
                    row.style.display = '';
                } else if (filterValue === 'high' && priority === 'high') {
                    row.style.display = '';
                } else if (filterValue === 'positive' && sentiment === 'positive') {
                    row.style.display = '';
                } else {
                    row.style.display = 'none';
                }
            });
        });
    });
});

function buildSentimentChart(counts) {
    const ctx = document.getElementById('sentimentChart');
    if (!ctx) return;
    
    const hasData = Object.values(counts).some(v => v > 0);
    
    // Default mock visualization parameters if empty
    const labels = ['Positive', 'Neutral', 'Negative'];
    const dataVals = hasData ? [counts.Positive, counts.Neutral, counts.Negative] : [0, 0, 0];
    const bgColors = [
        'rgba(16, 185, 129, 0.75)', // Positive: Emerald
        'rgba(245, 158, 11, 0.75)',  // Neutral: Gold
        'rgba(239, 68, 68, 0.75)'    // Negative: Crimson
    ];
    const hoverColors = [
        'rgba(16, 185, 129, 0.95)',
        'rgba(245, 158, 11, 0.95)',
        'rgba(239, 68, 68, 0.95)'
    ];

    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: dataVals,
                backgroundColor: bgColors,
                hoverBackgroundColor: hoverColors,
                borderWidth: 2,
                borderColor: 'rgba(30, 41, 59, 0.8)' // dark divider line
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: 'hsl(215, 20%, 75%)',
                        font: {
                            family: 'Plus Jakarta Sans',
                            size: 11
                        },
                        padding: 15
                    }
                }
            },
            cutout: '65%'
        }
    });
}

function buildPriorityChart(counts) {
    const ctx = document.getElementById('priorityChart');
    if (!ctx) return;

    const hasData = Object.values(counts).some(v => v > 0);
    const dataVals = hasData ? [counts.High, counts.Medium, counts.Low] : [0, 0, 0];

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['High', 'Medium', 'Low'],
            datasets: [{
                label: 'Meetings count',
                data: dataVals,
                backgroundColor: [
                    'rgba(239, 68, 68, 0.7)',  // Crimson
                    'rgba(245, 158, 11, 0.7)',  // Gold
                    'rgba(59, 130, 246, 0.7)'   // Ice blue
                ],
                borderWidth: 1,
                borderColor: [
                    'rgb(239, 68, 68)',
                    'rgb(245, 158, 11)',
                    'rgb(59, 130, 246)'
                ],
                borderRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false // Hide dataset labels
                }
            },
            scales: {
                x: {
                    grid: {
                        display: false
                    },
                    ticks: {
                        color: 'hsl(215, 20%, 75%)',
                        font: {
                            family: 'Plus Jakarta Sans'
                        }
                    }
                },
                y: {
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)'
                    },
                    ticks: {
                        color: 'hsl(215, 20%, 75%)',
                        font: {
                            family: 'Plus Jakarta Sans'
                        },
                        precision: 0,
                        beginAtZero: true
                    }
                }
            }
        }
    });
}
