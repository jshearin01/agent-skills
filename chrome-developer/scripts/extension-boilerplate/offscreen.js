/**
 * offscreen.js — MV3 Offscreen Document Script
 *
 * Runs DOM APIs (such as DOMParser) that are unavailable in service workers.
 * Always filter by `message.target === 'offscreen'` to avoid colliding with background listeners.
 */

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.target !== 'offscreen') return undefined;

  if (message.action === 'parseHtml') {
    const parser = new DOMParser();
    const doc = parser.parseFromString(message.html || '', 'text/html');
    const links = [...doc.querySelectorAll('a[href]')].map((a) => ({
      text: a.textContent.trim(),
      href: a.getAttribute('href'),
    }));
    sendResponse({ ok: true, title: doc.title, links });
    return false;
  }

  return undefined;
});
