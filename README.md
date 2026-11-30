# Pursotin 0.9.8.5

Pursotin is a web-based status board for 3D printers. It shows which printers are available, currently printing, ready for collection or experiencing an error.

- **[Project website](https://gerathh.github.io/pursotin/)** — See what Pursotin does and try the short print-and-collect simulation.
- **[Open the demo board](https://gerathh.github.io/pursotin/tilataulu/?preview)** — Explore the actual dashboard layout, printer details and seven-day history with read-only example data. No installation required.
- **[Suomenkielinen pikaohje](PIKAOHJE.fi.md)** — Asenna Pursotin Debianille ja käynnistä ensimmäinen simuloitu tulostus omalla tilataulullasi.

The project was created as a mini-project for the Server Management (Palvelinten hallinta) course at Haaga-Helia University of Applied Sciences.

**Lead developer:** Jere Pellinen · [GitHub](https://github.com/Gerathh) · [LinkedIn](https://www.linkedin.com/in/jere-pellinen-3946102ba/)  
**Co-developer:** Tommi Karell  
**License:** [GNU General Public License v3.0](LICENSE)

![Pursotin status board](images/pursotin.png)

## Features

The live board opens in Finnish and remembers an English language selection. Each card shows the printer, status, file, progress, remaining time and estimated finish when supplied. An estimated spool weight below **100 g** triggers a visible warning. Open **Lisätiedot ja historia** for model, filament, owner, temperatures, last update, optional camera link and recent jobs. The compact globe and FI/EN control in the top header switches language. The adjacent wall display button opens full screen and remains available to exit. The example lab link and optional browser alerts are placed in the footer to keep the main board clear.

**Fault acknowledgement.** On a live printer card, choose **Kuittaa häiriö** (Acknowledge fault) when you have seen the alert. Everyone sees the acknowledgement. A silent printer keeps its fault badge, with signal loss shown separately. The alert clears after both acknowledgement and recovery. [Issue #1](https://github.com/Gerathh/pursotin/issues/1)

SQLite stores printer names, models and job transitions. The seven-day report ranks printers by observed printing hours for jobs that ended in the period. The percentage divides those hours by 168 hours. It lists successful, failed and interrupted jobs, plus pickup delay when observed. Long jobs are clipped at the start of the window. Ongoing jobs are excluded. Missing telemetry limits the accuracy of these estimates.

**Katso esimerkki** on the installed board opens four fictional printers and 21 sample jobs spanning seven days. The example is frozen at installation time and never affects live counts. Outside demo mode, live cards appear when the first real or simulated status arrives. Browser alerts are opt-in while the board is open. They cover completion, faults, release and overdue pickup. Browsers require a secure context and notification permission.

## Installation

### Prerequisites

Start with a booted Debian 13 computer or VM using APT and systemd, a working Debian package mirror, internet access to GitHub and a regular user with sudo access. For the local desktop simulator, log into a graphical desktop with a web browser. A headless server can instead be controlled from a second Debian desktop. Tailscale and SSH are prerequisites only for remote control.

For a fresh or minimal Debian installation, follow the [step-by-step Finnish setup guide](PIKAOHJE.fi.md), including how to set up sudo and install Xfce and Firefox from a text console.

### Install on the Debian host

```bash
sudo apt update
sudo apt install -y ca-certificates git ansible
git clone https://github.com/Gerathh/pursotin.git
cd pursotin
ansible-playbook site.yml -K
```

Open **http://localhost:5000** on the Debian host. For an instant demo, choose **Katso esimerkki**. The playbook installs SQLite, Flask, Waitress, Paho, Mosquitto and Caddy. It provisions the database, demo records, the Linux service account, TLS certificate, MQTT accounts and ACL, operator password, local HTTPS proxy, simulator credentials and a nightly backup. Services start during installation and at boot. No SQL shell, account creation or separate application startup is needed.

**Upgrade from 0.6:** stop the manually launched Python process with Ctrl+C so port 5000 is available. In the repository run `git pull --ff-only` and rerun the playbook. Existing retained fields are loaded as unconfirmed until a fresh message arrives. Old anonymous MQTT publishers need the new authenticated TLS settings. Existing database contents and generated passwords survive reruns.

<details>
<summary>See the installation and the second playbook run on Debian</summary>

The first run installs the services and verifies the dashboard's broker connection.

![First Ansible run with the service units installed, broker connection verified and zero failures](images/ansiblesql.png)

The second run checks the SQLite example dataset and the services again. Its recap shows `changed=0` and `failed=0`.

![Second playbook run showing SQLite initialization, service checks and zero changes](images/idempotenttihanon.png)

</details>

<details>
<summary>Starting Python manually gives “Address already in use”</summary>

Ansible starts Pursotin as a systemd service. Run `systemctl is-active pursotin`. If it prints `active`, open http://localhost:5000 on the Debian host. If the service is inactive, use `sudo ss -ltnp 'sport = :5000'` to identify the process listening on the port.

![Manual startup reports a busy port, followed by systemctl confirming that Pursotin is active](images/palveluna.png)

</details>

### Access and accounts

| Use | Access |
|---|---|
| Read the board | Local browser, no login |
| Mark a completed print collected | Browser prompts for username `operator` and the generated password. Retrieve only that password with `sudo sed -n 's/^OPERATOR_PASSWORD=//p' /etc/pursotin/credentials`. |
| Send simulator data | The account that ran Ansible has a private Mosquitto client settings file. Override with `-e publisher_user=USERNAME` on first install if needed. |
| Bridge an HTTP device | Bearer token from the `PUBLISHER_PASSWORD` entry in the root-owned credentials file |
| Remote browser | Run `ssh -L 5000:127.0.0.1:5000 user@debian-host` on the viewing computer, then open localhost:5000. A Tailscale hostname or IP works for SSH. |
| Local HTTPS | https://localhost:8443. Trust the installation's Caddy root certificate from `/var/lib/pursotin-caddy/caddy/pki/authorities/local/root.crt` on the viewing device. |

Web and MQTT listeners bind to loopback. The self-signed broker certificate identifies localhost and 127.0.0.1, and the scripts verify it. For remote simulation, SSH to the host and run the same scripts there. To run a local publisher from another machine, forward port 1886 through SSH, securely provision the publisher account and trusted broker certificate on that client, and connect to localhost. Avoid distributing the board or operator password to publishers.

### Optional Docker Compose installation

On a Docker host with the Compose plugin, clone the repository and run `docker compose up -d --build`. Open http://localhost:5000. The one-shot initializer provisions accounts, certificates and volumes. SQLite and retained MQTT messages persist across container restarts. The container install serves HTTP on loopback; the systemd backup timer and Caddy proxy belong to the Ansible installation.

```bash
docker compose exec -e PURSOTIN_CLIENT_CONFIG=/client board bash simuloi.sh 1 20 Anturikotelo.stl
docker compose exec board sed -n 's/^OPERATOR_PASSWORD=//p' /client/credentials
```

### Local classroom demo without a pickup login

On the Ansible-installed Debian demo machine, run `sudo touch /etc/pursotin/local-demo` once, or enable the same persistent setting during installation with `ansible-playbook site.yml -K -e pursotin_local_demo=true`. Open http://localhost:5000 directly or through the documented SSH tunnel. **Merkitse noudetuksi** now confirms pickup without a sign-in prompt. The setting survives restarts and playbook runs. Remove the file with `sudo rm /etc/pursotin/local-demo` to restore the login. This opt-in applies to local pickup requests on port 5000; telemetry still requires its publisher token.

## Debian desktop simulator

After running the playbook, open **Pursotin-simulaattori** from the Debian desktop application menu as the user who installed the board. Choose one of the four demo printers, enter a filename and duration in seconds, and set nozzle temperature, bed temperature, material and remaining grams. Click **Avaa live-taulu**, then **Käynnistä tulostus**. The live board records the simulated job through the normal authenticated MQTT connection. Set the remaining material below 100 g to demonstrate the low-filament warning. **Simuloi häiriö** interrupts the running job. To run another print at the same time, select a different printer in the same window, set its job details and press **Käynnistä tulostus**. **Simuloi häiriö** targets the selected running job. After a job finishes, collect the part and press **Merkitse noudetuksi** on the live board before starting another job on that printer.

![Pursotin desktop simulator with Havu selected and the completed job ready for pickup](images/GUIsimu.png)

In this example, Havu has finished a 30-second simulation of `Anturikotelo.stl`. The operator selected PLA, a nozzle temperature of 215 °C and a bed temperature of 60 °C. Open the live board to see the same job and confirm pickup.

The simulator uses Säde (1), Havu (2), Loimu (3) and Usva (4). Reserve these IDs for the demo. **Avaa live-taulu** opens `/?simulator`, where the four demo printers start as ready to print when MQTT is connected. A demo printer last reported as available stays green while idle. A finished demo printer waits for pickup even after 90 seconds of silence. Open the live board at localhost:5000 to see changes. The read-only example on GitHub Pages is a separate snapshot. You can also launch the installed application with `python3 /opt/pursotin/tilataulu/simulaattori.py` in a Debian graphical session.

### Run the controls from another Debian computer over Tailscale

On the server, run `ansible-playbook site.yml -K -e pursotin_install_ssh_server=true` to install OpenSSH and enable and start the `ssh` service. Add `-e pursotin_local_demo=true` for local classroom pickup. Local-only installs skip SSH server management. Omitting the option later preserves an existing SSH service. Enable Tailscale on both computers. The existing SSH account must be reachable over the tailnet and able to run the installed simulator as the publisher user. Use a verified host key and a working SSH key/agent or Tailscale SSH login. Test once on the controller with `ssh USER@TAILSCALE-NAME true`, then `ssh -o BatchMode=yes USER@TAILSCALE-NAME true`. If the latter asks for setup or fails, finish SSH authentication before using the GUI.

On the second Debian desktop, install Git and Ansible, clone this repository and run `ansible-playbook simulator-client.yml -K`. This installs the desktop controller and SSH client without provisioning a second server. Open **Pursotin-simulaattori**, select **Etäyhteys Tailscalella** and enter the server address (for example `jere@lab-debian`). On the server's own desktop, leave the checkbox clear to run locally.

Both modes offer the same filenames, durations, temperatures, materials, progress, completion and fault controls. In remote mode only job settings cross SSH; the server publishes to its own broker using its existing publisher credentials. **Avaa live-taulu** opens the server board in the controller's browser through a private SSH tunnel. Keep the GUI open while viewing it. The tunnel prefers local port 5000; if occupied, it selects a free port and pickup uses the normal operator login there. Local classroom pickup without a prompt is available on port 5000 when explicitly enabled on the server. The public Pages preview is read-only.

## Usage

```bash
./tilataulu/tila.sh 2 vapaa
./tilataulu/simuloi.sh 1 20 Anturikotelo.stl
```

Use **Merkitse noudetuksi** after physically collecting the finished print. The server checks the reported state and waits for broker acknowledgements. Operator authentication is required unless the explicitly enabled localhost classroom demo is in use. It clears the previous job and returns the printer to available. Demonstration commands send finite bursts of updates. The four demo printers (IDs 1–4) stay ready for pickup until collected, even after 90 seconds.

MQTT topics use `tulostin/<numeric-id>/<field>`. Use `tila` with `vapaa`, `tulostaa`, `valmis` or `hairio`. Send `tiedosto` before `tila` when starting a job. Progress is `edistyminen` (0–100) and remaining seconds are `jaljella`. Optional fields are `nimi`, `malli`, `filamentti`, `grammat`, `omistaja`, `suutin`, `alusta` and `kamera` (a camera URL). Publish fresh heartbeat or telemetry at least once every 30 seconds, including while idle. Empty retained values remove a field; clearing the status removes its card. Retained replay never proves a device is online.

```bash
export XDG_CONFIG_HOME=/etc/pursotin/client
mosquitto_pub -h localhost -p 1886 -t tulostin/2/nimi -m Havu -r
mosquitto_pub -h localhost -p 1886 -t tulostin/2/filamentti -m PETG -r
mosquitto_pub -h localhost -p 1886 -t tulostin/2/grammat -m 65 -r
```

### Devices with HTTP instead of MQTT

A printer or a small adapter can POST normalized JSON to `/api/tulostin/2/telemetry` with `Authorization: Bearer <publisher password>`. For example, send `{"nimi":"Havu","tila":"tulostaa","tiedosto":"Kotelo.stl","grammat":65}` with content type `application/json`. The backend republishes these fields into the same MQTT topics and processes the state last. An adapter for a read-only HTTP printer would poll its documented endpoint, map its fields and POST them here. The board's history and UI work identically for both paths. A manufacturer-specific mapping and hardware verification are required.

### How many printers support MQTT?

The [ha-bambulab integration](https://github.com/greghesp/ha-bambulab#supported-printers) lists **16 Bambu Lab models** as checked on 29 November 2026. These are candidates for an adapter to Pursotin's topic format. Firmware, LAN settings and read/write permissions matter. See the [integration notes](https://github.com/greghesp/ha-bambulab/blob/main/docs/index.mdx).

| Documented family | Models |
|---|---|
| A | A1, A1 Mini, A2L |
| P | P1P, P1S, P2S, P3C |
| X | X1, X1 Carbon, X1E, X2D |
| H | H2C, H2D, H2D Pro, H2S, H3C |

No representative market-wide MQTT percentage was found. For illustration only, two native MQTT devices in a fictional four-printer lab give 50% native coverage. The other two could use HTTP adapters. [OctoPrint's MQTT plugin](https://plugins.octoprint.org/plugins/mqtt/) and [Moonraker](https://moonraker.readthedocs.io/en/latest/external_api/introduction/) are host-level integration routes. They do not establish native printer support. [MQTT](https://mqtt.org/) uses lightweight publish/subscribe messages: devices send changes once, the broker distributes them, and retained fields restore the most recent known values after reconnect.

## Operations and verification

```bash
systemctl status pursotin mosquitto pursotin-https
journalctl -u pursotin -n 50
curl -i http://localhost:5000/api/tilat
curl 'http://localhost:5000/api/history?demo=1'
systemctl list-timers pursotin-backup.timer
sudo systemctl start pursotin-backup.service
sudo sqlite3 /var/backups/pursotin/board-pursotin.db 'PRAGMA integrity_check'
PYTHONPATH=tilataulu python3 -m unittest discover -s tests
ansible-playbook site.yml -K
```

The final playbook task waits until the application answers with an active broker connection. A second run on an unchanged host should report zero changes. The backup uses SQLite's online backup API and replaces the previous local snapshot. For recovery, stop `pursotin`, save the current database separately, install the verified backup as `/var/lib/pursotin/board.db` owned by `pursotin` with mode 0600, then restart the service. Keep off-host backups for host loss.

The [public website](https://gerathh.github.io/pursotin/) contains a standalone browser simulation. The live MQTT board runs on the Debian host.

### Optional external notifications

To send live completion, release and fault events to an existing automation, set `PURSOTIN_WEBHOOK=https://...` in a root-only `/etc/pursotin/notifications` file and restart `pursotin`. The receiver gets a JSON object such as `{"printer":"2","event":"valmis","timestamp":1795968000}`. The receiver can route it to Teams, Telegram or email. The relay is best-effort and logs delivery failures; browser notifications also work independently.

## Future updates

- Printer reservations, a waiting list and next-user notifications
- HTTP support for printers without native MQTT: poll a documented printer or print-server API and forward status updates to Pursotin’s existing telemetry endpoint.
- Hardware-tested Bambu, OctoPrint and Moonraker adapters
- Maintenance scheduling and individual operator accounts

### Reprint a previous job (proposed)

A first step would be a **Simulate this job again** action in the job history. It would start a new simulated job using the original filename and settings and keep the earlier run in the history.

For physical printers, Pursotin could accept the original STL model and its sliced G-code when a job is submitted, store the files once in SQLite and link each run to them. **Print again** would show the saved printer, nozzle and material settings. After checking compatibility and confirming that the printer reports itself idle, the operator could start a new run through a supported print server’s HTTP API. MQTT would carry progress updates back to the board. The STL could be sliced again for a different printer or setup.

### Possible uses for the desktop GUI

- **Printer management:** A lab operator could select a physical printer, inspect its current job and request a pause through a model-specific adapter. The GUI would show the printer's acknowledgement before marking it paused.
- **Maintenance and filament changes:** When replacing a spool or nozzle, staff could record the material, starting weight or replacement date against that printer. The next shift could see what changed.
- **Classroom exercises:** A teacher could save a repeatable scenario, such as a low spool on Havu followed by a fault on Usva, and rerun it for each group without occupying a physical printer.

## Authors and contributions

### Jere Pellinen - Lead developer

- Overall technical direction, architecture and primary implementation
- Ansible playbook and roles, Mosquitto configuration and infrastructure automation
- Original HTML and JavaScript implementation, dashboard design and project website
- Integration, troubleshooting and technical guidance throughout the project

### Tommi Karell - Co-developer

- Contributions to the Python backend, MQTT message handling and printer simulation scripts
- Contributions to JavaScript development and joint testing and troubleshooting

Jere and Tommi tested the system together and set up the remote demonstration.

## Changelog

### 0.9.8.5 · 2026-11-30

- Fixed [#2](https://github.com/Gerathh/pursotin/issues/2). Simulated printers reject new jobs while printing or waiting for pickup, including starts from a second controller or the command line.
- Run jobs on different printers from one desktop window locally or over SSH. Interrupt only the selected printer. Closing the window offers to interrupt all its active jobs.

### 0.9.8.4 · 2026-11-30

- Keep printer faults visible across stale telemetry, disconnects and board restarts. Choose **Kuittaa häiriö** to acknowledge a fault for everyone. The fault clears once the operator has acknowledged it and the printer has reported recovery. Acknowledgement uses the pickup access rules and sends no command to the printer.

### 0.9.8.3 · 2026-11-30

- Added a proposal to the README and project website for replaying a simulated job and eventually reprinting an archived file on a compatible printer.

### 0.9.8.2 · 2026-11-30

- Show the four named printers as ready to print at startup in the simulator and local classroom demo. Available printers stay ready while idle. Stale active jobs and a lost broker connection still show “Ei tuoretta tilatietoa”.
- Fixed an indentation error in the demo status handler that prevented the service from starting.

### 0.9.8.1 · 2026-11-30

- Added printer-side HTTP adapters to the roadmap in the README and on the project website.

### 0.9.8 · 2026-11-30

- Redesigned the project website, including its navigation, printer cards and responsive layout.
- Put the project website, interactive print-and-collect simulation and read-only demo board in context at the top of the README.
- Describe each contributor’s role and the work they did together.
- Scroll simulation controls into view before clicking them in the mobile browser test.

### 0.9.7 · 2026-11-30

- Added pickup confirmation to the project website simulation. Collect a finished print to clear its job and return its printer to Available.

### 0.9.6 · 2026-11-30

- Added optional Ansible provisioning of the SSH server for two-computer demos and verified it with a second playbook run and the remote simulator test.

### 0.9.5 · 2026-11-30

- Documented the prerequisites and manual setup for a fresh Debian 13 installation, including sudo, a graphical desktop, first-run service checks and optional SSH over Tailscale.

### 0.9.4 · 2026-11-30

- Added a Finnish quick start covering fresh installs, existing checkouts, the first simulated print and the optional remote controller.

### 0.9.3 · 2026-11-30

- Added a screenshot and worked example of the Debian desktop simulator. Documented possible GUI extensions for physical printers, maintenance records and repeatable classroom exercises.

### 0.9.2 · 2026-11-30

- Unified the four demo printer IDs across the desktop simulator, shell scripts and website. The live simulator and classroom boards show Säde, Havu, Loimu and Usva before the first job.
- Named cards distinguish waiting for an initial signal, stale data and a confirmed ready-to-print state. Old inactive desktop simulator cards (901–904) are hidden from the demo roster; job history is retained.

### 0.9.1 · 2026-11-29

- Added a local/Tailscale selector and SSH destination to the Debian desktop simulator.
- Added a client-only Ansible install, authenticated remote job control, and an SSH tunnel for viewing the remote board in the controller's browser.
- Moved job execution into a shared worker so local and remote jobs use the same controls and per-printer lock. Closing the control stream interrupts a running simulation.
- Added end-to-end tests for GUI start, telemetry, completion, fault injection and opening the board through an SSH tunnel.

### 0.9.0 · 2026-11-29

- Added a Debian desktop launcher and graphical MQTT simulator with configurable print jobs, temperatures and filament levels.
- Added buttons to open the live board, start a job and simulate a fault.

### 0.8.2 · 2026-11-29

- Simplified the board layout: globe and FI/EN language switch, plus wall display, in the header.
- Moved optional browser alerts and the live/example navigation to the footer.
- Kept the wall display exit control accessible and added accessible names and pressed states to utility buttons.
- Added an explicit Ansible option for persistent localhost classroom pickup without a sign-in prompt; authenticated access remains the default.
- Updated the public website, installation guide and version identifiers.

### 0.8.1 · 2026-11-29

- Added an opt-in localhost classroom mode for one-click pickup without an operator prompt.
- Varied pickup delays in new and previously installed demo histories and refreshed the public example.
- Documented Debian installation, repeat playbook runs and service status with screenshots.

### 0.8 · 2026-11-29

- Introduced SQLite printer profiles, job history, seven-day statistics and a separate fictional lab.
- Added bilingual views, wall display, fresh/stale state, ETA, filament warnings, camera links, telemetry details and opt-in browser alerts.
- Added authenticated HTTP telemetry and operator collection. Automated installation, MQTT TLS and accounts, HTTPS, systemd and backups.
- Updated the public website and documented MQTT coverage, HTTP adapters and installation.

### 0.6 · 2026-11-29

Baseline before the SQLite release. The entries below describe its development stages.

### 2026-11-29 – Status colours and accessibility

- Changed the printing (Varattu) indicator, text and animated progress bar from blue to soft red.
- Updated the error (Häiriö) status to a brighter red and added a distinct exclamation mark.
- Added a continuous, slow pulse to the error indicator while the printer remains in an error state.
- Retained readable status labels and support for the browser's reduced-motion preference.
- Selected the two updated status colours using a calculated text contrast target of at least 4.5:1 on the tested dark background. This is not a full accessibility audit.

### 2026-11-29 – Interactive collection confirmation

- Added the Merkitse noudetuksi (Mark as collected) button to every printer card.
- Enabled the button only when the printer is ready for collection, the connections are available and no confirmation is in progress.
- Added a Flask POST endpoint with server-side status validation.
- Added MQTT publishing with retained messages and broker acknowledgement to clear the previous job and return the printer to available.
- Added feedback for failed confirmations and connection problems.
- Extended the dashboard from one-way monitoring to two-way interaction through MQTT.

### 2026-11-29 – Branding and public website

- Added the Pursotin logo to the project website and the live dashboard.
- Added a Flask route for serving the logo and a browser favicon for the dashboard.
- Published the project overview as the root `index.html` on GitHub Pages.
- Updated the dashboard screenshot in `images/pursotin.png`.
- Updated author roles, contribution descriptions, profile links and project documentation.

### 2026-11-29 – Dashboard redesign and configuration consistency

- Redesigned the dashboard with a responsive dark interface, status summary cards and animated progress bars.
- Preserved existing printer cards between updates instead of rebuilding them on every poll.
- Added connection indicators and clearer status descriptions.
- Standardised the default MQTT port to TCP 1886 across the broker configuration, backend and Bash scripts.
- Simplified startup and remote simulation examples.

### 2026-11-29 – Initial working implementation

- Created the project repository and added automated Mosquitto installation and configuration with Ansible.
- Added the dashboard role and Python dependencies (Flask and Paho MQTT).
- Implemented the MQTT subscriber, Flask status API, HTML/JavaScript dashboard and Bash scripts for printer status and print simulation.
- Added setup and usage instructions, technology descriptions and the GPLv3 licence.

For individual changes, see the [Git commit history](https://github.com/Gerathh/pursotin/commits/main/).

## Sources and tools

- [Ansible documentation](https://docs.ansible.com/)
- [Eclipse Mosquitto](https://mosquitto.org/)
- [Tailscale documentation](https://tailscale.com/docs/)
- [Flask documentation](https://flask.palletsprojects.com/)
- [Eclipse Paho MQTT](https://eclipse.dev/paho/)
- [Tero Karvinen – Server Management (Palvelinten hallinta)](https://terokarvinen.com/palvelinten-hallinta/)

Claude was used to assist with the initial structure of the Python and JavaScript code. ChatGPT was used to assist with the HTML dashboard design.


## License

This project is licensed under the [GNU General Public License v3.0](LICENSE).
