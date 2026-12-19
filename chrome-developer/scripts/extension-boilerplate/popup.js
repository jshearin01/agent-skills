/**
 * popup.js — Extension Action Popup Script
 */

const btn = document.getElementById('summarize-btn');
const output = document.getElementById('output');

btn?.addEventListener('click', async () => {
  output.textContent = 'Extracting page content...';
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab?.id) throw new Error('No active tab found');

    const extracted = await chrome.tabs.sendMessage(tab.id, { action: 'extractContent' });
    const text = extracted?.content?.text || '';
    if (!text) throw new Error('No readable text on this page');

    output.textContent = 'Processing...';
    const response = await chrome.runtime.sendMessage({ action: 'processText', text });
    if (!response?.ok) throw new Error(response?.error || 'Processing failed');

    output.textContent = `${response.result.summary}\n\n[source: ${response.result.source}]`;
  } catch (err) {
    output.textContent = `Error: ${err.message}`;
  }
});
