/**
 * background.js — Extension Service Worker (MV3)
 *
 * Key rules:
 * 1. Register ALL listeners synchronously at top level
 * 2. Never rely on global variables for durable state (use chrome.storage / IndexedDB)
 * 3. Use chrome.alarms for periodic work (not setInterval/setTimeout)
 * 4. Use offscreen documents for DOM APIs (never expose offscreen.html in web_accessible_resources)
 */

// 1x1 transparent PNG data URL fallback so notifications work without bundled icon files
const FALLBACK_ICON_DATA_URL =
  'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=';

// ─────────────────────────────────────────────────────────
// LISTENER REGISTRATION (must be synchronous, top-level)
// Note: chrome.action.onClicked does NOT fire when action.default_popup is set
// in manifest.json. Remove default_popup if you want to handle action clicks here.
// ─────────────────────────────────────────────────────────

chrome.runtime.onInstalled.addListener(onInstalled);
chrome.runtime.onMessage.addListener(onMessage);
chrome.alarms.onAlarm.addListener(onAlarm);
chrome.contextMenus.onClicked.addListener(onContextMenuClicked);

// ─────────────────────────────────────────────────────────
// INSTALLATION / UPGRADE
// ─────────────────────────────────────────────────────────

async function onInstalled({ reason, previousVersion }) {
  if (reason === 'install') {
    await chrome.storage.local.set({
      settings: { theme: 'light', notifications: true },
      version: chrome.runtime.getManifest().version,
      installDate: Date.now(),
    });

    chrome.contextMenus.create({
      id: 'process-selection',
      title: 'Process with Extension',
      contexts: ['selection'],
    });

    // Periodic alarm (minimum 30s = 0.5 min)
    chrome.alarms.create('sync', { periodInMinutes: 30 });
    console.log('[bg] Extension installed');
  }

  if (reason === 'update') {
    console.log(`[bg] Updated from ${previousVersion}`);
    await chrome.storage.local.set({
      version: chrome.runtime.getManifest().version,
    });
  }
}

// ─────────────────────────────────────────────────────────
// MESSAGE HANDLER
// ─────────────────────────────────────────────────────────

function onMessage(message, sender, sendResponse) {
  // Ignore messages targeting the offscreen document
  if (message.target && message.target !== 'background') return;

  const handlers = {
    getSettings: () => getSettings(),
    updateSettings: () => updateSettings(message.updates),
    processText: () => processText(message.text),
    parseHtmlOffscreen: () => runInOffscreen(message.html),
  };

  const handler = handlers[message.action];
  if (!handler) return;

  handler()
    .then((result) => sendResponse({ ok: true, result }))
    .catch((err) => sendResponse({ ok: false, error: err.message }));

  return true; // Keep message channel open for async response
}

// ─────────────────────────────────────────────────────────
// STORAGE HELPERS
// ─────────────────────────────────────────────────────────

async function getSettings() {
  const { settings = {} } = await chrome.storage.local.get('settings');
  return settings;
}

async function updateSettings(updates) {
  const current = await getSettings();
  const next = { ...current, ...updates };
  await chrome.storage.local.set({ settings: next });
  return next;
}

// ─────────────────────────────────────────────────────────
// OFFSCREEN DOCUMENT
// ─────────────────────────────────────────────────────────

let creatingOffscreen = null;

async function ensureOffscreenDocument() {
  const url = chrome.runtime.getURL('offscreen.html');
  const contexts = await chrome.runtime.getContexts({
    contextTypes: ['OFFSCREEN_DOCUMENT'],
    documentUrls: [url],
  });

  if (contexts.length > 0) return;

  if (creatingOffscreen) {
    await creatingOffscreen;
    return;
  }

  creatingOffscreen = chrome.offscreen.createDocument({
    url: 'offscreen.html',
    reasons: ['DOM_PARSER'],
    justification: 'Parse HTML content using DOMParser outside the service worker',
  });
  try {
    await creatingOffscreen;
  } finally {
    creatingOffscreen = null;
  }
}

async function runInOffscreen(html) {
  await ensureOffscreenDocument();
  return chrome.runtime.sendMessage({
    target: 'offscreen',
    action: 'parseHtml',
    html,
  });
}

// ─────────────────────────────────────────────────────────
// ALARM HANDLER
// ─────────────────────────────────────────────────────────

async function onAlarm({ name }) {
  if (name === 'sync') {
    await performSync();
  }
}

async function performSync() {
  const { lastSync } = await chrome.storage.local.get('lastSync');
  const now = Date.now();
  if (lastSync && now - lastSync < 25 * 60 * 1000) return;

  try {
    console.log('[bg] Syncing...');
    await chrome.storage.local.set({ lastSync: now });
  } catch (error) {
    console.error('[bg] Sync failed:', error);
  }
}

// ─────────────────────────────────────────────────────────
// CONTEXT MENU
// ─────────────────────────────────────────────────────────

async function onContextMenuClicked({ menuItemId, selectionText }) {
  if (menuItemId !== 'process-selection' || !selectionText) return;

  const result = await processText(selectionText);

  chrome.notifications.create({
    type: 'basic',
    iconUrl: FALLBACK_ICON_DATA_URL,
    title: 'Processing Result',
    message: result.summary || 'Processing complete',
  });
}

// ─────────────────────────────────────────────────────────
// CORE LOGIC (Chrome Built-in AI with Fallback)
// ─────────────────────────────────────────────────────────

async function processText(text = '') {
  if ('LanguageModel' in globalThis) {
    const status = await LanguageModel.availability();
    if (status === 'available') {
      // Modern Prompt API uses initialPrompts (legacy systemPrompt was removed)
      const session = await LanguageModel.create({
        initialPrompts: [
          { role: 'system', content: 'Summarize the provided text in one concise sentence.' },
        ],
      });
      try {
        const summary = await session.prompt(text.slice(0, 2000));
        return { summary, source: 'chrome-builtin-ai' };
      } finally {
        session.destroy();
      }
    }
  }

  const wordCount = text.split(/\s+/).filter(Boolean).length;
  return { summary: `${wordCount} words`, source: 'fallback' };
}
