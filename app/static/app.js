async function getJson(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }
  return response.json();
}

function byId(id) {
  return document.getElementById(id);
}

function showJson(el, data) {
  el.textContent = JSON.stringify(data, null, 2);
}

byId('uploadBtn').addEventListener('click', async () => {
  const files = byId('fileInput').files;
  const target = byId('uploadResult');

  if (!files.length) {
    target.textContent = 'Choose at least one file first.';
    return;
  }

  const form = new FormData();
  for (const file of files) {
    form.append('files', file);
  }

  target.textContent = 'Uploading and indexing...';

  try {
    const data = await getJson('/api/upload', {
      method: 'POST',
      body: form,
    });
    showJson(target, data);
  } catch (error) {
    target.textContent = String(error);
  }
});

byId('searchBtn').addEventListener('click', async () => {
  const q = byId('queryInput').value.trim() || '*:*';
  const target = byId('searchResult');
  target.innerHTML = 'Searching...';

  try {
    const data = await getJson(`/api/search?q=${encodeURIComponent(q)}`);
    const docs = data.response?.docs || [];
    const highlights = data.highlighting || {};

    if (!docs.length) {
      target.textContent = 'No documents found.';
      return;
    }

    target.innerHTML = docs
      .map((doc) => {
        const hl = highlights[doc.id] || {};
        const snippets = [...(hl.content || []), ...(hl.title || []), ...(hl.description || [])].join(' ... ');
        return `<div class="doc"><strong>${(doc.title || ['(no title)'])[0]}</strong><br/>id: ${doc.id}<br/>file: ${doc.source_file || '-'}<br/>score: ${doc.score ?? '-'}<br/><span>${snippets || ''}</span></div>`;
      })
      .join('');
  } catch (error) {
    target.textContent = String(error);
  }
});

byId('analyzeBtn').addEventListener('click', async () => {
  const text = byId('analysisInput').value;
  const target = byId('analysisFlow');
  target.innerHTML = 'Analyzing...';

  try {
    const data = await getJson(`/api/analyze?text=${encodeURIComponent(text)}`);
    const analysis = data.analysis?.field_types?.text_general?.index || [];

    const steps = [];
    steps.push(`<span class="step raw">raw: ${text}</span>`);

    const stagePairs = [];
    for (let i = 0; i < analysis.length; i += 2) {
      const stageName = analysis[i];
      const stageTokens = analysis[i + 1];
      if (typeof stageName === 'string' && Array.isArray(stageTokens)) {
        stagePairs.push({ name: stageName, tokens: stageTokens });
      }
    }

    const lastStage = stagePairs[stagePairs.length - 1];
    if (lastStage?.tokens?.length) {
      const finalTokens = lastStage.tokens.map((t) => t.text).join(', ');
      steps.push(`<span class="step final">final tokens: ${finalTokens}</span>`);
    }

    for (const stage of stagePairs) {
      const preview = stage.tokens.slice(0, 5).map((t) => t.text).join(', ');
      const shortName = stage.name.split('.').slice(-1)[0];
      steps.push(`<span class="step">${shortName}: ${preview || '(no tokens)'}</span>`);
    }

    target.innerHTML = steps.join('');
  } catch (error) {
    target.textContent = String(error);
  }
});

byId('invertedBtn').addEventListener('click', async () => {
  const prefix = byId('prefixInput').value.trim();
  const target = byId('invertedResult');
  target.textContent = 'Building term -> docs map...';

  try {
    const data = await getJson(`/api/inverted?field=content&prefix=${encodeURIComponent(prefix)}&limit=10`);
    const rows = data.preview || [];
    if (!rows.length) {
      target.textContent = 'No terms found for this prefix.';
      return;
    }

    target.innerHTML = rows
      .map((item) => {
        const docs = (item.sample_docs || []).map((d) => `${d.id}`).join(', ') || '-';
        return `<div class="doc"><strong>${item.term}</strong> -> [${docs}] <br/>docFreq=${item.doc_frequency}</div>`;
      })
      .join('');
  } catch (error) {
    target.textContent = String(error);
  }
});

(async () => {
  try {
    await getJson('/api/health');
  } catch (error) {
    byId('uploadResult').textContent = `Solr not reachable yet: ${error}`;
  }
})();
