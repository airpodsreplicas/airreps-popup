<div align="center">

<img src="assets/banner.svg" alt="airreps-popup — Toggle the iOS AirPods popup and serial number on Mac or Windows" width="100%" />

<br />

[![Tests](https://github.com/airpodsreplicas/airreps-popup/actions/workflows/test.yml/badge.svg)](https://github.com/airpodsreplicas/airreps-popup/actions/workflows/test.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab?logo=python&logoColor=white)
![Platforms](https://img.shields.io/badge/platform-macOS%20%7C%20Windows%20%7C%20Linux-0f172a)
![License: MIT](https://img.shields.io/badge/license-MIT-22c55e)

<p>
  <strong>Turn the iOS "AirPods connected" popup on or off — and change the serial number — directly from macOS or Windows.</strong><br />
  No Android phone and no FlyCC required. Changes live in earbud firmware, so they stick on iPhone and every other device.
</p>

<p>
  <a href="#-quick-start">Quick Start</a> ·
  <a href="#-commands">Commands</a> ·
  <a href="#-manual-install">Manual Install</a> ·
  <a href="#-transports">Transports</a> ·
  <a href="#-how-it-works">How It Works</a> ·
  <a href="#-faq">FAQ</a>
</p>

</div>

---

> [!WARNING]
> **AirPods Pro 3 V7 TB (YFY / Airoha 1571) only.**
> Before writing anything, the tool checks the YFY settings channel (`0x2100`) and refuses to touch units that don't answer it, so other chipsets aren't overwritten. Every write is read back and verified.

---

## ✨ Features

| Feature | Details |
| :--- | :--- |
| **Popup Toggle** | Suppress (`off`) or restore (`on`) the iOS connect popup — stored in firmware (`id 3`), survives reboots & re-pairing. |
| **Serial Editor** | Read or write the firmware serial (`NVKEY 0xFB01`) to **both earbuds** via peer relay (max 30 ASCII chars). |
| **Zero-Setup One-Liner** | Automatically installs Python 3.10+ if missing, sets up an isolated venv, and launches the interactive menu. |
| **Auto Device Picker** | Lists your paired earbuds on both **macOS** and **Windows** — no need to hunt for Bluetooth addresses. |
| **Safe by Default** | Validates the YFY firmware response before touching any setting, then reads back to confirm every write. |

---

## 🚀 Quick Start

Pair the earbuds to your computer first and take them **out of the case** (with FlyCC disconnected on your phone). Paste one line and follow the interactive menu:

### macOS / Linux (Terminal)

```sh
curl -fsSL https://raw.githubusercontent.com/airpodsreplicas/airreps-popup/main/install.sh | bash
```

### Windows (PowerShell)

```powershell
irm https://raw.githubusercontent.com/airpodsreplicas/airreps-popup/main/install.ps1 | iex
```

<details>
<summary><strong>Skip the menu and run a command directly</strong></summary>

**macOS / Linux:**

```sh
curl -fsSL https://raw.githubusercontent.com/airpodsreplicas/airreps-popup/main/install.sh | bash -s -- off
```

**Windows (PowerShell):**

```powershell
$env:AIRREPS_POPUP_CMD='off'; irm https://raw.githubusercontent.com/airpodsreplicas/airreps-popup/main/install.ps1 | iex
```

</details>

---

## 💻 CLI Preview

```text
 █████╗ ██╗██████╗ ██████╗ ███████╗██████╗ ███████╗
██╔══██╗██║██╔══██╗██╔══██╗██╔════╝██╔══██╗██╔════╝
███████║██║██████╔╝██████╔╝█████╗  ██████╔╝███████╗
██╔══██║██║██╔══██╗██╔══██╗██╔══╝  ██╔═══╝ ╚════██║
██║  ██║██║██║  ██║██║  ██║███████╗██║     ███████║
╚═╝  ╚═╝╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚═╝     ╚══════╝
  ─────────────────────────────────────────────────
  POPUP & SERIAL TOOL · Pro 3 V7 TB · v1.0.0

What do you want to do?
  1) Turn the popup OFF
  2) Turn the popup ON
  3) Just show the current state
  4) Set the serial number
Pick 1-4: 1
```

---

## 🧭 Commands

| Command | Description |
| :--- | :--- |
| `airreps-popup` | Launch the interactive menu |
| `airreps-popup status` | Read the current popup state without changing anything |
| `airreps-popup off` | Suppress the iOS connect popup |
| `airreps-popup on` | Restore the iOS connect popup |
| `airreps-popup serial` | Show the current firmware serial number |
| `airreps-popup serial <VALUE>` | Write a new serial number (ASCII, max 30 chars) to both buds |

### Options

| Flag | Description |
| :--- | :--- |
| `--address <MAC>` | Connect directly to a Bluetooth address (e.g. `07:11:31:10:81:90`) |
| `--transport <auto\|rfcomm\|ble>` | Force transport mode (default: `auto`) |
| `--name <FILTER>` | BLE discovery name filter when using `--transport ble` |
| `--no-banner` | Skip printing the startup banner |

### Examples

```sh
airreps-popup status
airreps-popup off --address 07:11:31:10:81:90
airreps-popup serial
airreps-popup serial QXNRHHYXP6
```

> [!NOTE]
> After setting a new serial, **reconnect or re-pair** the earbuds for the updated value to show in iOS About / Bluetooth settings. Per-bud left/right hardware serials are baked per unit and are not modified.

---

## 📦 Manual Install

If you prefer installing it locally instead of using the one-liner:

**macOS / Linux:**

```sh
git clone https://github.com/airpodsreplicas/airreps-popup.git
cd airreps-popup
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

**Windows (PowerShell):**

```powershell
git clone https://github.com/airpodsreplicas/airreps-popup.git
cd airreps-popup
py -m venv .venv
.venv\Scripts\activate
pip install -e .
```

Or run straight from the repo without installing: `python run.py status`.

---

## 📡 Transports

| Mode | Platforms | Notes |
| :--- | :--- | :--- |
| `auto` *(default)* | macOS, Windows, Linux | Uses `rfcomm` on macOS & Windows, `ble` on Linux |
| `rfcomm` | macOS, Windows | Bluetooth Classic RFCOMM (channel 21) — preferred for Airoha RACE |
| `ble` | Linux (fallback) | Bluetooth LE GATT fallback; earbuds must be out of the case and advertising |

---

## 🔧 How It Works

`airreps-popup` speaks the Airoha **RACE** binary protocol over Bluetooth Classic RFCOMM (SPP channel 21):

```text
Popup (vendor command 0x2100):
  read all   : 05 5A 03 00 00 21 0A
  set id 3   : 05 5A 08 00 00 21 0F 03 00 00 <0|1> 00
               (0 = popup on, 1 = popup suppressed)

Serial (NVKEY 0xFB01 + peer relay):
  read       : 05 5A 06 00 00 0A 01 FB E8 03
  write      : 05 5A <len> 00 01 0A 01 FB <ascii bytes>
  relay peer : wrapped in RACE relay (0x0D01) so both earbuds stay in sync
```

Only vendor setting `id 3` (popup) or `NVKEY 0xFB01` (serial) is touched; all other settings are left intact. See [`airreps_popup/protocol.py`](airreps_popup/protocol.py) for frame details.

---

## ❓ FAQ

<details>
<summary><strong>Does turning the popup off affect audio, ANC, or controls on iPhone?</strong></summary>

No. It only suppresses the iOS connect animation popup. Pairing, audio, ANC, transparency, touch controls, and battery reporting work identically. You can turn it back on anytime with `airreps-popup on`.

</details>

<details>
<summary><strong>It says it can't open the Bluetooth channel — why?</strong></summary>

The RACE RFCOMM channel is exclusive. Make sure **FlyCC (on your phone) is closed/disconnected**, the earbuds are **out of the case** and paired to the computer, and no other app is holding the control link.

</details>

<details>
<summary><strong>Does it work on other AirPods replicas?</strong></summary>

It is specifically built and tested for the **AirPods Pro 3 V7 TB** (Airoha 1571, YFY firmware). Other Airoha chipsets and Jieli/Huilian clones use different settings layouts, so the tool refuses to write unless the unit answers the YFY settings channel.

</details>

---

## 🛠️ Development

```sh
python -m unittest discover -s tests -v
ruff check .
```

| Module | Responsibility |
| :--- | :--- |
| `airreps_popup/protocol.py` | RACE frame builders & response parsers (`0x2100`, `NVKEY 0xFB01`, relay) |
| `airreps_popup/banner.py` | ANSI Shadow MOTD banner with color & ASCII fallback |
| `airreps_popup/transport/` | macOS IOBluetooth RFCOMM, Windows RFCOMM socket, BLE GATT fallback |
| `airreps_popup/devices.py` / `devices_windows.py` | Paired earbud discovery & interactive picker |

---

## 📄 License

[MIT](LICENSE)
