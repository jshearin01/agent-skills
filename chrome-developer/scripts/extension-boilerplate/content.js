/**
 * content.js — Content Script
 *
 * Runs in an ISOLATED JavaScript world on web pages.
 * Has DOM access but cannot read page's JS variables.
 * Use chrome.runtime.sendMessage to communicate with background.
 */

chrome.runtime.onMessage.addListener(onBackgroundMessage);
window.addEventListener('message', onPageMessage);

function onBackgroundMessage(message, sender, sendResponse) {
  if (message.action === 'highlight') {
    highlightElements(message.selector);
    sendResponse({ ok: true });
    return false; // Synchronous response — do NOT return true
  }

  if (message.action === 'extractContent') {
    sendResponse({ ok: true, content: extractPageContent() });
    return false; // Synchronous response
  }

  // Return undefined for unhandled messages so other listeners can respond
  return undefined;
}

function onPageMessage(event) {
  // Security: only accept messages from the same window
  if (event.source !== window) return;
  if (!event.data?.extensionBridge) return;

  chrome.runtime.sendMessage(event.data.payload);
}

function highlightElements(selector) {
  if (typeof selector !== 'string' || !selector.trim()) return;
  document.querySelectorAll(selector).forEach((el) => {
    el.style.outline = '2px solid #4285f4';
    el.style.outlineOffset = '2px';
  });
}

function extractPageContent() {
  return {
    title: document.title,
    url: window.location.href,
    text: (document.body?.innerText || '').slice(0, 10000),
    metaDescription: document.querySelector('meta[name="description"]')?.content || '',
    h1s: [...document.querySelectorAll('h1')].map((el) => el.textContent.trim()),
  };
}
