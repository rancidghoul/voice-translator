// static/js/main.js
document.addEventListener('DOMContentLoaded', () => {
  // Elements
  const sourceSelect = document.getElementById('source-lang-select');
  const targetSelect = document.getElementById('target-lang-select');
  const sourceText = document.getElementById('source-text');
  const targetText = document.getElementById('target-text');
  const translateBtn = document.getElementById('translate-btn');
  const micBtn = document.getElementById('mic-btn');
  const speakBtn = document.getElementById('speak-btn');
  const copyBtn = document.getElementById('copy-btn');
  const downloadBtn = document.getElementById('download-btn');
  const saveToggleBtn = document.getElementById('save-toggle-btn');
  const uploadBtn = document.getElementById('upload-btn');
  const docInput = document.getElementById('doc-input');
  const historyPanel = document.getElementById('history-panel-content');
  const historyCount = document.getElementById('history-count');
  const tabs = document.querySelectorAll('.tab');
  const clearHistoryBtn = document.getElementById('clear-history-btn');
  const swapBtn = document.getElementById('swap-btn');
  const themeToggleBtn = document.getElementById('theme-toggle-btn');

  // Conversation elements
  const conversationModal = document.getElementById('conversation-modal');
  const convToggleBtn = document.getElementById('conv-toggle-btn');
  const closeModalBtn = document.getElementById('close-modal-btn');
  const convTranscript = document.getElementById('conversation-transcript');
  const convStatus = document.getElementById('conv-status');
  const convALang = document.getElementById('conv-a-lang');
  const convBLang = document.getElementById('conv-b-lang');

  // Cultural context elements
  const culturalPanel = document.querySelector('.cultural-panel');
  const closeCulturalBtn = document.getElementById('close-cultural-btn');
  const culturalContext = document.getElementById('cultural-context');

  // State
  let state = {
    source_lang: 'auto',
    target_lang: 'en',
    current_audio: null,
    theme: localStorage.getItem('theme') || 'dark',
    activeTab: 'history',
    selectedHistoryId: null,
    conversationActive: false,
    last_translation: ''
  };

  // Theme init
  if (state.theme === 'dark') document.body.classList.add('dark-mode');
  else document.body.classList.remove('dark-mode');

  themeToggleBtn.addEventListener('click', () => {
    if (state.theme === 'dark') {
      state.theme = 'light';
      document.body.classList.remove('dark-mode');
    } else {
      state.theme = 'dark';
      document.body.classList.add('dark-mode');
    }
    localStorage.setItem('theme', state.theme);
  });

  // Close cultural panel
  closeCulturalBtn.addEventListener('click', () => {
    culturalPanel.style.display = 'none';
  });

  // Utility: show history entries
  async function fetchHistory() {
    try {
      const tab = state.activeTab;
      const url = tab === 'saved' ? '/saved' : '/history';
      const res = await fetch(url);
      const items = await res.json();
      renderHistory(items);
    } catch (err) {
      console.error('history fetch error', err);
      historyPanel.innerHTML = '<div class="small-txt">Unable to load history.</div>';
    }
  }

  function formatLangPair(item) {
    return `${item.source_lang} → ${item.target_lang}`;
  }

  function createHistoryItem(item) {
    const wrapper = document.createElement('div');
    wrapper.className = 'history-item';

    const top = document.createElement('div');
    top.className = 'history-top';

    const langs = document.createElement('div');
    langs.className = 'langs';
    langs.textContent = formatLangPair(item);

    const actions = document.createElement('div');
    actions.className = 'h-actions';

    const playBtn = document.createElement('button');
    playBtn.className = 'h-btn';
    playBtn.title = 'Play speech';
    playBtn.innerText = '🔊';
    playBtn.onclick = async () => {
      try {
        const res = await fetch('/translate', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ text: item.translated_text, source_lang: item.source_lang, target_lang: item.target_lang })
        });
        const data = await res.json();
        if (data.audio_data) {
          const audio = new Audio(`data:audio/mp3;base64,${data.audio_data}`);
          audio.play();
        }
      } catch (e) { console.error(e); }
    };

    const copyBtnLocal = document.createElement('button');
    copyBtnLocal.className = 'h-btn';
    copyBtnLocal.title = 'Copy translation';
    copyBtnLocal.innerText = 'Copy';
    copyBtnLocal.onclick = () => {
      navigator.clipboard.writeText(item.translated_text).then(() => {
        copyBtnLocal.innerText = 'Copied';
        setTimeout(()=> copyBtnLocal.innerText = 'Copy', 1200);
      });
    };

    const downloadBtnLocal = document.createElement('button');
    downloadBtnLocal.className = 'h-btn';
    downloadBtnLocal.title = 'Download .txt';
    downloadBtnLocal.innerText = '⬇';
    downloadBtnLocal.onclick = () => {
      const blob = new Blob([item.translated_text], { type: 'text/plain' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `translation-${item.id || Date.now()}.txt`;
      a.click();
      URL.revokeObjectURL(a.href);
    };

    const saveBtn = document.createElement('button');
    saveBtn.className = 'h-btn';
    saveBtn.title = 'Save / Unsave';
    saveBtn.innerText = item.is_saved ? '★' : '☆';
    saveBtn.onclick = async () => {
      const res = await fetch(`/toggle-saved/${encodeURIComponent(item.id)}`, { method: 'POST' });
      if (res.ok) fetchHistory();
    };

    const deleteBtn = document.createElement('button');
    deleteBtn.className = 'h-btn';
    deleteBtn.title = 'Delete';
    deleteBtn.innerText = '✖';
    deleteBtn.onclick = async () => {
      if (!confirm('Delete this item?')) return;
      const res = await fetch(`/delete/${encodeURIComponent(item.id)}`, { method: 'POST' });
      if (res.ok) fetchHistory();
    };

    actions.append(playBtn, copyBtnLocal, downloadBtnLocal, saveBtn, deleteBtn);

    top.append(langs, actions);

    const sourceP = document.createElement('div');
    sourceP.className = 'small-txt';
    sourceP.innerText = item.source_text;

    const translatedP = document.createElement('div');
    translatedP.style.fontWeight = '700';
    translatedP.innerText = item.translated_text;

    wrapper.append(top, sourceP, translatedP);
    wrapper.onclick = () => {
      // Load into main editor
      sourceText.value = item.source_text;
      targetText.innerText = item.translated_text;
      state.selectedHistoryId = item.id;
      saveToggleBtn.innerText = item.is_saved ? 'Unsave' : 'Save';
    };
    return wrapper;
  }

  function renderHistory(list) {
    historyPanel.innerHTML = '';
    if (!Array.isArray(list) || list.length === 0) {
      historyPanel.innerHTML = '<div class="small-txt">No entries yet.</div>';
      historyCount.innerText = '0';
      return;
    }
    list.forEach(item => historyPanel.appendChild(createHistoryItem(item)));
    historyCount.innerText = String(list.length);
  }

  // Tab switching
  tabs.forEach(t => t.addEventListener('click', () => {
    tabs.forEach(x => x.classList.remove('active'));
    t.classList.add('active');
    state.activeTab = t.dataset.tab;
    fetchHistory();
  }));

  // Function to fetch cultural context
  async function fetchCulturalContext(sourceText, translatedText, sourceLang, targetLang) {
    try {
      const res = await fetch('/cultural-context', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          source_text: sourceText,
          translated_text: translatedText,
          source_lang: sourceLang,
          target_lang: targetLang
        })
      });
      
      if (!res.ok) throw new Error('Cultural context fetch failed');
      
      const data = await res.json();
      return data.tips || [];
    } catch (err) {
      console.error('Cultural context error:', err);
      return [];
    }
  }

  // Function to display cultural tips
  function displayCulturalTips(tips) {
    if (!tips || tips.length === 0) {
      culturalContext.innerHTML = `
        <div class="cultural-tip">
          <div class="tip-icon">💡</div>
          <div class="tip-content">
            <p>No specific cultural notes for this translation.</p>
          </div>
        </div>
      `;
      return;
    }
    
    culturalContext.innerHTML = '';
    
    tips.forEach(tip => {
      const tipEl = document.createElement('div');
      tipEl.className = 'cultural-tip';
      
      let icon = '💡';
      if (tip.type === 'formality') icon = '🎩';
      if (tip.type === 'non_verbal') icon = '👐';
      if (tip.type === 'cultural_norm') icon = '🌍';
      
      let formalityBadge = '';
      if (tip.type === 'formality') {
        formalityBadge = `<span class="formality formality-${tip.level}">${tip.level}</span>`;
      }
      
      let suggestions = '';
      if (tip.suggestions && tip.suggestions.length > 0) {
        suggestions = `
          <div>Suggestions:</div>
          <ul class="suggestion-list">
            ${tip.suggestions.map(s => `<li>${s}</li>`).join('')}
          </ul>
        `;
      }
      
      let tags = '';
      if (tip.tags && tip.tags.length > 0) {
        tags = `
          <div class="context-tags">
            ${tip.tags.map(tag => `<span class="context-tag">${tag}</span>`).join('')}
          </div>
        `;
      }
      
      tipEl.innerHTML = `
        <div class="tip-icon">${icon}</div>
        <div class="tip-content">
          ${formalityBadge}
          <p>${tip.description}</p>
          ${suggestions}
          ${tags}
        </div>
      `;
      
      culturalContext.appendChild(tipEl);
    });
    
    culturalPanel.style.display = 'block';
  }

  // Core translate function
  async function translate() {
    const text = sourceText.value.trim();
    if (!text) return alert('Enter text to translate.');
    targetText.innerText = 'Translating…';
    if (state.current_audio) {
      try { state.current_audio.pause(); } catch(e){}
      state.current_audio = null;
    }
    try {
      const res = await fetch('/translate', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ text, source_lang: sourceSelect.value, target_lang: targetSelect.value })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Translation failed');
      targetText.innerText = data.translated_text || '';
      state.last_translation = data.translated_text;
      
      if (data.audio_data) {
        state.current_audio = new Audio(`data:audio/mp3;base64,${data.audio_data}`);
      } else {
        state.current_audio = null;
      }
      
      // Get cultural context
      const tips = await fetchCulturalContext(
        text, 
        data.translated_text, 
        sourceSelect.value, 
        targetSelect.value
      );
      
      displayCulturalTips(tips);
      
      fetchHistory();
      saveToggleBtn.innerText = data.is_saved ? 'Unsave' : 'Save';
      state.selectedHistoryId = data.id || null;
    } catch (err) {
      targetText.innerText = `Error: ${err.message}`;
    }
  }

  translateBtn.addEventListener('click', translate);

  // Add event listener to target text for selection-based cultural tips
  targetText.addEventListener('mouseup', async function() {
    const selection = window.getSelection().toString().trim();
    if (selection && selection !== state.last_translation) {
      const tips = await fetchCulturalContext(
        '', 
        selection, 
        state.source_lang, 
        state.target_lang
      );
      
      if (tips.length > 0) {
        displayCulturalTips(tips);
      }
    }
  });

  // Upload file
  document.getElementById('upload-btn').addEventListener('click', () => docInput.click());
  docInput.addEventListener('change', async (ev) => {
    const file = ev.target.files[0];
    if (!file) return;
    sourceText.value = `Processing ${file.name}…`;
    const form = new FormData();
    form.append('file', file);
    form.append('source_lang', sourceSelect.value);
    form.append('target_lang', targetSelect.value);
    try {
      const res = await fetch('/upload', { method: 'POST', body: form });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Upload failed');
      sourceText.value = data.source_text || '';
      targetText.innerText = data.translated_text || '';
      state.last_translation = data.translated_text;
      
      // Get cultural context for uploaded content
      const tips = await fetchCulturalContext(
        data.source_text, 
        data.translated_text, 
        sourceSelect.value, 
        targetSelect.value
      );
      
      displayCulturalTips(tips);
      
      fetchHistory();
    } catch (err) {
      sourceText.value = `Error: ${err.message}`;
    } finally {
      ev.target.value = '';
    }
  });

  // Mic (single phrase)
  const recognition = window.SpeechRecognition || window.webkitSpeechRecognition ? new (window.SpeechRecognition || window.webkitSpeechRecognition)() : null;
  if (recognition) {
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang =  sourceSelect.value || 'en-US';
    sourceSelect.addEventListener('change', () => {
      if (recognition) recognition.lang = sourceSelect.value || 'en-US';
    });
    micBtn.addEventListener('click', () => {
      try {
        recognition.start();
      }
      catch (e) { console.error(e); }
    });
    recognition.onresult = (event) => {
      const speechResult = event.results[0][0].transcript;
      sourceText.value = speechResult;
      translate();
    };
    recognition.onerror = (event) => {
      console.error('Speech recognition error', event);
      alert('Speech recognition error: ' + event.error);
    };
  } else {
    micBtn.style.display = 'none';
  }


  // Play translation audio
  speakBtn.addEventListener('click', () => {
    if (!state.current_audio) return alert('No audio available. Translate first.');
    try { state.current_audio.play(); } catch (e) { console.error(e); }
  });

  // Copy translation
  copyBtn.addEventListener('click', () => {
    const txt = targetText.innerText || '';
    if (!txt) return;
    navigator.clipboard.writeText(txt).then(() => {
      copyBtn.innerText = 'Copied';
      setTimeout(()=> copyBtn.innerText = 'Copy', 1000);
    });
  });

  // Download current translation
  downloadBtn.addEventListener('click', () => {
    const txt = targetText.innerText || '';
    if (!txt) return;
    const blob = new Blob([txt], { type: 'text/plain' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `translation-${Date.now()}.txt`;
    a.click();
    URL.revokeObjectURL(a.href);
  });

  // Save/Unsave current
  saveToggleBtn.addEventListener('click', async () => {
    if (!state.selectedHistoryId) return alert('Select an item from history to toggle save.');
    const res = await fetch(`/toggle-saved/${encodeURIComponent(state.selectedHistoryId)}`, { method: 'POST' });
    if (res.ok) fetchHistory();
  });

  // Clear history
  clearHistoryBtn.addEventListener('click', async () => {
    if (!confirm('Clear all saved history on the server?')) return;
    const res = await fetch('/clear-history', { method: 'POST' });
    if (res.ok) fetchHistory();
  });

  // Swap languages
  swapBtn.addEventListener('click', () => {
    const s = sourceSelect.value;
    const t = targetSelect.value;
    sourceSelect.value = t;
    targetSelect.value = s;
    // swap text content too
    const st = sourceText.value;
    sourceText.value = targetText.innerText || '';
    targetText.innerText = st;
  });

  // Conversation mode (simple two-speaker loop)
  let convRecA = null, convRecB = null;
  convToggleBtn.addEventListener('click', async () => {
    if (!window.SpeechRecognition && !window.webkitSpeechRecognition) {
      alert('Conversation requires SpeechRecognition in the browser.');
      return;
    }
    state.conversationActive = !state.conversationActive;
    convToggleBtn.innerText = state.conversationActive ? 'Stop' : 'Start';
    convStatus.innerText = state.conversationActive ? 'Listening...' : 'Stopped';
    if (state.conversationActive) {
      // Create two recognizers and alternate
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      convRecA = new SR();
      convRecB = new SR();
      convRecA.lang = convALang.value || 'en-US';
      convRecB.lang = convBLang.value || 'es-ES';
      convRecA.continuous = false;
      convRecB.continuous = false;

      const runTurn = (rec, role) => {
        if (!state.conversationActive) return;
        rec.start();
        rec.onresult = async (ev) => {
          const txt = ev.results[0][0].transcript;
          const msgEl = document.createElement('div');
          msgEl.className = role === 'A' ? 'msg user' : 'msg bot';
          msgEl.textContent = txt;
          convTranscript.appendChild(msgEl);
          convTranscript.scrollTop = convTranscript.scrollHeight;

          // Translate the message
          try {
            const res = await fetch('/translate', {
              method: 'POST',
              headers: {'Content-Type': 'application/json'},
              body: JSON.stringify({ text: txt, source_lang: role === 'A' ? convALang.value : convBLang.value, target_lang: role === 'A' ? convBLang.value : convALang.value })
            });
            const data = await res.json();
            const transEl = document.createElement('div');
            transEl.className = role === 'A' ? 'msg bot' : 'msg user';
            transEl.textContent = data.translated_text || '[no translation]';
            convTranscript.appendChild(transEl);
            convTranscript.scrollTop = convTranscript.scrollHeight;
          } catch (e) {
            console.error(e);
          }

          // After result, run other recognizer
          setTimeout(()=> {
            if (state.conversationActive) {
              if (role === 'A') runTurn(convRecB, 'B');
              else runTurn(convRecA, 'A');
            }
          }, 350);
        };
        rec.onerror = () => {
          if (state.conversationActive) {
            // continue alternating
            setTimeout(()=> {
              if (role === 'A') runTurn(convRecB, 'B'); else runTurn(convRecA, 'A');
            }, 400);
          }
        };
      };

      // start conversation with A
      runTurn(convRecA, 'A');
    } else {
      // stop and cleanup
      try { convRecA && convRecA.stop(); convRecB && convRecB.stop(); } catch(e){}
      convTranscript.innerHTML += '<div class="small-txt">Conversation ended.</div>';
    }
  });

  closeModalBtn.addEventListener('click', () => {
    conversationModal.style.display = 'none';
    if (state.conversationActive) convToggleBtn.click();
  });
  document.getElementById('conversation-btn')?.addEventListener('click', () => {
    conversationModal.style.display = 'flex';
  });

  // Delete endpoint handler and general actions are handled in history list
  // Initial fetch
  fetchHistory();
});