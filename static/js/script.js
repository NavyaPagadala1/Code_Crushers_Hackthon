document.getElementById('newsForm').addEventListener('submit', async function (event) {
  event.preventDefault();

  const text = document.getElementById('newsText').value.trim();
  const loading = document.getElementById('loading');
  const resultCard = document.getElementById('resultCard');

  if (!text) {
    alert('Please enter some news text.');
    return;
  }

  loading.style.display = 'block';
  resultCard.style.display = 'none';

  const response = await fetch('/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text })
  });

  const data = await response.json();
  loading.style.display = 'none';

  if (data.error) {
    alert(data.error);
    return;
  }

  document.getElementById('prediction').textContent = `${data.label} NEWS`;
  document.getElementById('prediction').className = data.label === 'Real' ? 'text-success fw-bold' : 'text-danger fw-bold';
  const bar = document.getElementById('confidenceBar');
  bar.style.width = `${data.confidence}%`;
  bar.textContent = `${data.confidence}%`;
  bar.className = `progress-bar ${data.label === 'Real' ? 'bg-success' : 'bg-danger'}`;
  document.getElementById('summary').textContent = data.summary;
  document.getElementById('sentiment').textContent = data.sentiment;
  document.getElementById('suspiciousMarkers').textContent = (data.analysis.suspicious_markers || []).join(', ') || 'None';
  document.getElementById('evidenceMarkers').textContent = (data.analysis.evidence_markers || []).join(', ') || 'None';
  document.getElementById('sourceScore').textContent = data.analysis.source_score;
  document.getElementById('emotionScore').textContent = data.analysis.emotion_score;
  resultCard.style.display = 'block';
});
