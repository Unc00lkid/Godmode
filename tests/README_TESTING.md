# Дальнейшее тестирование на реальных ОС

Автотесты (`python3 -m unittest discover -s tests`) покрывают логику,
не зависящую от реальной ОС: обнаружение платформ по `/etc/os-release`,
адаптивные меню, геометрию интерфейса, валидацию ввода. Проверить
поведение на настоящих Windows и macOS нужно вручную по этим шагам.

## Windows 10 / 11

1. Установи Python 3.9+ (python.org или Microsoft Store, «Add to PATH»).
2. `powershell -ExecutionPolicy Bypass -File install.ps1`
3. Запусти `%LOCALAPPDATA%\godmode-bin\godmode.cmd` в Windows Terminal.
   - [ ] Заголовок, столбцы, Exit и Cathedral-декор отрисовываются (ANSI включается автоматически; если видны «крякозябры» — проверь, что используется Windows Terminal, а не древний conhost).
   - [ ] Строка платформы под Exit показывает `Windows 10/11`.
   - [ ] SYSTEM: обзор системы показывает CPU/RAM/диск C: (через psutil).
   - [ ] PROCESSES: список процессов, завершение процесса работает.
   - [ ] PACKAGES: меню из 5 пунктов (winget). `winget search` из GODMODE возвращает результаты. Если winget отсутствует — модуль сообщает, что пакетный менеджер не найден.
   - [ ] SERVICES: список служб через PowerShell; запуск/остановка без прав администратора дают понятную ошибку и предупреждение GODMODE.
   - [ ] NETWORK: `ipconfig /all`, ping (`-n 4`), DNS через Get-DnsClientServerAddress.
   - [ ] CLEANER: временные файлы `%TEMP%`, большие файлы, диски через psutil.
   - [ ] CONFIGURATION: открывает PowerShell-профиль и settings.json Windows Terminal.
   - [ ] Анимация запуска: быстрое печатание GODMODE без задержек.

## macOS

1. `./install.sh` (нужен python3 — `xcode-select --install` ставит его).
2. `godmode` в Terminal.app или iTerm2.
   - [ ] Строка платформы показывает `macOS <версия> (brew)` (или без brew, если его нет).
   - [ ] SYSTEM: CPU модель через `sysctl`, uptime, load average через os.getloadavg.
   - [ ] PACKAGES: без Homebrew модуль сообщает, что пакетный менеджер не найден; с Homebrew — 7 пунктов, включая cleanup и autoremove.
   - [ ] SERVICES: `launchctl list`, статус через `launchctl print`, brew services (если brew есть).
   - [ ] NETWORK: `ifconfig`, Wi-Fi через `airport -I`, `scutil --dns`, `networksetup -listallnetworkservices`.
   - [ ] CLEANER: `brew cleanup` с предпросмотром.
   - [ ] CONFIGURATION: `~/.zshrc`, kitty/alacritty, `~/.gitconfig`.

## Arch Linux (регрессия)

   - [ ] Все 8 модулей работают как раньше: pacman (`-Syu`, `-Ss`, `-S`, `-R`, `-Q`, `-Qdt`), кэш `-Sc`, AUR через yay, systemd, nmcli, iw.
   - [ ] Очистка сиротских пакетов через `pacman -Rns` с подтверждением.

## Debian / Ubuntu / Fedora / openSUSE

   - [ ] Соответствующие пункты кэша/autoremove в CLEANER и PACKAGES.
   - [ ] `apt` / `dnf` / `zypper` команды запускаются с sudo-подтверждением.
