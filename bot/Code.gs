// Задача 2: Telegram-бот @iloyou### — email из сообщения записывается на лист «Задача 2».
// Работает внутри Google Таблицы (Расширения → Apps Script), сервер не нужен.
// Токен бота НЕ пишется в код: Настройки проекта → Свойства скрипта → BOT_TOKEN.

const SHEET_NAME = 'Задача 2';
const EMAIL_RE = /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g;

function doPost(e) {
  try {
    const update = JSON.parse(e.postData.contents);
    const msg = update.message || update.edited_message;
    if (!msg || !msg.text) return ok_();
    const chatId = msg.chat.id;

    if (msg.text.trim() === '/start') {
      send_(chatId, 'Привет! Пришлите email — я запишу его в таблицу.');
      return ok_();
    }

    const emails = msg.text.match(EMAIL_RE);
    if (!emails) {
      send_(chatId, 'Не вижу email. Пример: name@example.com');
      return ok_();
    }

    const sheet = SpreadsheetApp.getActive().getSheetByName(SHEET_NAME);
    const when = Utilities.formatDate(new Date(), 'Asia/Bangkok', 'dd.MM.yyyy HH:mm:ss');
    const user = msg.from && msg.from.username ? '@' + msg.from.username : '';
    const lock = LockService.getScriptLock();
    lock.waitLock(10000);
    try {
      emails.forEach(function (em) {
        sheet.appendRow([when, em.toLowerCase(), user, String(msg.from ? msg.from.id : '')]);
      });
    } finally {
      lock.releaseLock();
    }
    send_(chatId, 'Записал в таблицу: ' + emails.join(', '));
  } catch (err) {
    console.error(err);
  }
  return ok_();
}

function send_(chatId, text) {
  const token = PropertiesService.getScriptProperties().getProperty('BOT_TOKEN');
  UrlFetchApp.fetch('https://api.telegram.org/bot' + token + '/sendMessage', {
    method: 'post',
    contentType: 'application/json',
    payload: JSON.stringify({ chat_id: chatId, text: text }),
    muteHttpExceptions: true,
  });
}

function ok_() {
  return ContentService.createTextOutput('ok');
}

// После развёртывания достаточно один раз открыть ссылку веб-приложения (…/exec) в браузере:
// скрипт сам привяжет бота к этому адресу и покажет ответ Telegram.
function doGet() {
  const token = PropertiesService.getScriptProperties().getProperty('BOT_TOKEN');
  if (!token) return ContentService.createTextOutput('Нет BOT_TOKEN в свойствах скрипта');
  SpreadsheetApp.getActive().getSheetByName(SHEET_NAME); // доступ к таблице проверяется сразу
  const url = ScriptApp.getService().getUrl();
  const res = UrlFetchApp.fetch('https://api.telegram.org/bot' + token +
    '/setWebhook?drop_pending_updates=true&url=' + encodeURIComponent(url), { muteHttpExceptions: true });
  return ContentService.createTextOutput('Webhook: ' + res.getContentText());
}
