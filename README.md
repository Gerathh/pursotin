# Pursotin

Pursotin is a web-based status board for 3D printers. It shows which printers are available, currently printing, ready for collection or experiencing an error.

The project was created as a mini-project for the Server Management (Palvelinten hallinta) course at Haaga-Helia University of Applied Sciences.

**Developer:** Jere Pellinen · [GitHub](https://github.com/Gerathh) · [LinkedIn](https://www.linkedin.com/in/jere-pellinen-3946102ba/)  
**Co-developer:** Tommi Karell  
**License:** [GNU General Public License v3.0](LICENSE)  
**Project website:** [Explore Pursotin](https://gerathh.github.io/pursotin/)

![Pursotin status board](images/pursotin.png)

## Features

- Near real-time status monitoring of multiple 3D printers
- Printing progress as a percentage
- Estimated remaining printing time
- Current print job filename
- Automatic dashboard updates every second
- Printer simulation without physical 3D printers
- Remote communication through Tailscale
- Automated installation and configuration with Ansible

## Technologies

| Technology | Purpose |
|---|---|
| Debian 13 | Operating system |
| Ansible | Automated installation and configuration |
| Eclipse Mosquitto | MQTT message broker |
| Python | Application backend |
| Paho MQTT | Receiving MQTT messages |
| Flask | Web server and API |
| HTML and CSS | Dashboard structure and appearance |
| JavaScript | Automatic dashboard updates |
| Bash | Printer status and printing simulation |
| Tailscale | Remote communication between computers |
| Git and GitHub | Version control |

## Requirements

- Debian 13
- Internet connection
- User account with sudo privileges
- Git and Ansible
- Web browser
- Tailscale (optional, required for the remote demonstration)

## Installation

### 1. Install Git and Ansible

```bash
sudo apt update
sudo apt install git ansible
```

### 2. Clone the repository

```bash
git clone https://github.com/Gerathh/pursotin.git
cd pursotin
```

### 3. Run the Ansible playbook

```bash
ansible-playbook site.yml
```

If sudo requires a password:

```bash
ansible-playbook site.yml -K
```

Ansible installs and configures:

- Mosquitto MQTT broker
- Mosquitto client tools
- Flask
- Paho MQTT
- MQTT listener configuration
- Mosquitto system service

The MQTT broker uses TCP port `1886` and listens on localhost.

### 4. Start the dashboard

```bash
cd tilataulu
python3 tilataulu.py
```

Open the dashboard in your browser:

http://localhost:5000

If you are accessing the dashboard from another computer,
replace `localhost` with the IP address of the Debian machine
running the dashboard.

Keep the Python application running and open another terminal for sending printer status updates.

## Usage

Run the following commands from the `tilataulu` directory.

### Changing printer status

The `tila.sh` script is used to manually change the status of a printer.

```bash
./tila.sh 1 vapaa
```

Available status values:

| Value | Description |
|---|---|
| `vapaa` | Available |
| `tulostaa` | Printing |
| `valmis` | Ready for collection |
| `hairio` | Error |

For example, to report an error on printer 2:

```bash
./tila.sh 2 hairio
```

To mark printer 2 as available again:

```bash
./tila.sh 2 vapaa
```

### Simulating a print job

The `simuloi.sh` script simulates a complete printing process.

```bash
./simuloi.sh 1 20 Anturikotelo.stl
```

The arguments are:

- `1` - Printer number
- `20` - Printing duration in seconds
- `Anturikotelo.stl` - File name

During the simulation, the dashboard displays the printing progress and remaining time. Once the simulation finishes, the printer status changes to ready for collection.

### Testing multiple printers

```bash
./tila.sh 1 vapaa
./tila.sh 2 hairio
./tila.sh 3 valmis
./simuloi.sh 4 30 TestModel.stl
```

The dashboard should now display four printers with different statuses.

### Confirming collection

When a printer is ready for collection, click **Merkitse noudetuksi** (Mark as collected) on the dashboard. The button is disabled for all other printer states. The Flask API checks the current status before clearing the retained job data and publishing the available state to MQTT.

The printer returns to available on all connected dashboards. Use this feature only after physically collecting the print. The demo has no user authentication and is intended for a trusted network.

## How it works

The printer simulation scripts publish MQTT messages to the Mosquitto broker. The Python application subscribes to these messages using Paho MQTT.

Flask provides the printer status information through an API, and JavaScript fetches the latest information every second to update the dashboard.

```text
Printer simulation
        |
        v
Mosquitto MQTT broker
        |
        v
Python / Paho MQTT
        |
        v
Flask API
        |
        v
HTML / JavaScript dashboard
```

MQTT topics follow this structure:

```text
tulostin/<printer-number>/<field>
```

For example:

```text
tulostin/1/tila
tulostin/1/tiedosto
tulostin/1/edistyminen
tulostin/1/jaljella
```

MQTT retained messages allow the dashboard to receive the latest stored printer information when it starts.

## Remote demonstration with Tailscale

The dashboard and printer simulation can run on separate computers.

Install Tailscale on both Debian machines by following the official installation instructions:

https://tailscale.com/download/linux

Make sure both computers can communicate through Tailscale.

On the computer running Mosquitto:

```bash
tailscale ip -4
```

Since Mosquitto listens on localhost, use Tailscale Serve to forward the MQTT port within the tailnet:

```bash
sudo tailscale serve --bg --tcp=1886 tcp://127.0.0.1:1886
```

Check the configuration:

```bash
tailscale serve status
```

On the second computer, install the MQTT client tools:

```bash
sudo apt update
sudo apt install git mosquitto-clients
```

Clone the repository and enter the dashboard directory:

```bash
git clone https://github.com/Gerathh/pursotin.git
cd pursotin/tilataulu
```

Send a printer status update:

```bash
MQTT_HOST=100.x.y.z ./tila.sh 2 hairio
```

Or simulate a print job:

```bash
MQTT_HOST=100.x.y.z ./simuloi.sh 3 30 TestModel.stl
```

Replace `100.x.y.z` with the actual Tailscale IP address of the computer running Mosquitto.

The dashboard should now receive printer updates from the remote computer.

This configuration is intended for demonstration purposes in a trusted network, not for public internet access.

## Infrastructure as Code

Ansible is used to automate the installation and configuration of the project dependencies and the MQTT broker.

The configuration is stored in the GitHub repository, which acts as the single source of truth for the managed configuration.

The Ansible roles are designed to be idempotent. Running the playbook again should not make unnecessary changes if the system is already in the desired state.

To verify idempotency, run the playbook twice:

```bash
ansible-playbook site.yml
ansible-playbook site.yml
```

The expected result of the second run is:

```text
changed=0
unreachable=0
failed=0
```

The Bash scripts are used for printer simulation, not for infrastructure configuration.

## Troubleshooting

### Check if Mosquitto is running

```bash
systemctl status mosquitto
```

### Check if Mosquitto is listening on port 1886

```bash
ss -ltn | grep 1886
```

### Monitor incoming MQTT messages

```bash
mosquitto_sub -h 127.0.0.1 -p 1886 -t 'tulostin/#' -v
```

Press `Ctrl+C` to stop monitoring.

### Check the Flask API

Open the following address in your browser:

http://localhost:5000/api/tilat

This displays the current printer data in JSON format.

### Check the Tailscale connection

```bash
tailscale status
tailscale ping 100.x.y.z
```

## Project structure

```text
pursotin/
├── LICENSE
├── README.md
├── index.html
├── site.yml
├── images/
│   ├── pursotin.png
│   └── pursotinlogo.png
├── roles/
│   ├── mosquitto/
│   │   ├── defaults/
│   │   ├── handlers/
│   │   ├── tasks/
│   │   └── templates/
│   └── tilataulu/
│       └── tasks/
└── tilataulu/
    ├── index.html
    ├── tilataulu.py
    ├── tila.sh
    ├── simuloi.sh
    └── README-tilataulu.md
```

## Authors and contributions

### Jere Pellinen - Developer

- Overall technical direction, architecture and primary implementation
- Ansible playbook and roles, Mosquitto configuration and infrastructure automation
- Original HTML and JavaScript implementation, dashboard design and project website
- Integration, troubleshooting and technical guidance throughout the project

Jere estimates that he carried out approximately 90% of the overall project work.

### Tommi Karell - Co-developer

- Contributions to the Python backend, MQTT message handling and printer simulation scripts
- Contributions to JavaScript development and joint testing and troubleshooting

Tommi worked on these components with technical guidance from Jere. Both participated in the remote demonstration setup.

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
