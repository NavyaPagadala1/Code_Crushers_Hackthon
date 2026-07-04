function analyzeNews() {
  const input = document.getElementById('news').value.trim();
  const loading = document.getElementById('loading');
  const resultCard = document.getElementById('resultCard');
  const prediction = document.getElementById('prediction');
  const confidenceBar = document.getElementById('confidenceBar');
  const summary = document.getElementById('summary');
  const sentiment = document.getElementById('sentiment');
  const keywords = document.getElementById('keywords');

  if (!input) {
    alert('Please paste a news article first.');
    return;
  }

  loading.style.display = 'block';
  resultCard.style.display = 'none';

  setTimeout(() => {
    const text = input.toLowerCase();
    let isFake = false;
    let score = 0.78;

    const suspiciousWords = [
      'breaking', 'shocking', 'urgent', 'you won\'t believe',
      'exclusive', 'secret', 'scandal', 'conspiracy', 'fake', 'rumor'
    ];

    const realWords = [
      'reported', 'official', 'confirmed', 'evidence', 'according to',
      'verified', 'study', 'research', 'government', 'agency'
    ];

    const foundSuspicious = suspiciousWords.filter(word => text.includes(word));
    const foundReal = realWords.filter(word => text.includes(word));

    if (foundSuspicious.length > foundReal.length) {
      isFake = true;
      score = 0.86;
    } else if (foundReal.length >= 2) {
      isFake = false;
      score = 0.91;
    } else {
      isFake = false;
      score = 0.72;
    }

    const label = isFake ? 'FAKE NEWS' : 'REAL NEWS';
    const sentimentText = isFake ? 'Negative 😟' : 'Balanced 🙂';
    const summaryText = isFake
      ? 'The article uses emotional language and sensational phrasing often linked with misinformation.'
      : 'The article includes evidence-based wording and a more balanced, credible tone.';

    const keywordList = [
      'Emotion', 'Source', 'Evidence', 'Verification', 'Context'
    ];

    prediction.textContent = label;
    prediction.className = isFake ? 'text-danger fw-bold' : 'text-success fw-bold';
    confidenceBar.style.width = `${Math.round(score * 100)}%`;
    confidenceBar.textContent = `${Math.round(score * 100)}%`;
    confidenceBar.className = `progress-bar ${isFake ? 'bg-danger' : 'bg-success'}`;
    summary.textContent = summaryText;
    sentiment.textContent = sentimentText;
    keywords.innerHTML = keywordList.map(k => `<span class="badge bg-primary me-2">${k}</span>`).join('');

    loading.style.display = 'none';
    resultCard.style.display = 'block';
  }, 1500);
}
