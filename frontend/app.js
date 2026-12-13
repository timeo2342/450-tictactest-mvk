async function displayVersion(url, element, label) {
  try {
    const response = await fetch(url, { cache: 'no-store', signal: AbortSignal.timeout(5000) });
    if (!response.ok) throw new Error('Version nicht verfügbar');
    const { version } = await response.json();
    if (typeof version !== 'string') throw new Error('Ungültige Version');
    element.textContent = label + ': ' + version;
  } catch {
    element.textContent = label + ': nicht erreichbar';
  }
}

const settings = window.TICTACTEST_CONFIG;
const terminal = document.querySelector('#console');
const status = document.querySelector('#status');
const start = document.querySelector('#new-game');

if (!settings || !/^https?:\/\//.test(settings.consoleUrl)) {
  status.textContent = 'Die Spielkonsole ist nicht konfiguriert.';
} else {
  const environment = document.querySelector('#environment');
  environment.textContent = settings.banner;
  environment.hidden = !settings.banner;
  const openGame = () => {
    terminal.src = settings.consoleUrl;
    terminal.hidden = false;
    status.textContent = 'Klicke in die Konsole, um einen Zug einzugeben.';
  };
  start.disabled = false;
  start.addEventListener('click', openGame);
  openGame();
  displayVersion('./version.json', document.querySelector('#frontend-version'), 'Frontend');
  displayVersion(new URL('version.json', settings.consoleUrl), document.querySelector('#backend-version'), 'Backend');
}
