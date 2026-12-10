# airreps-popup

Turn the iOS "AirPods connected" popup **on or off** on the **AirPods Pro 3
V7 TB** — from a **Mac or Windows PC**, no Android and no FlyCC needed.

The popup is a flag stored in the **earbud firmware** (vendor setting `id 3`).
It is not an app setting, so once you change it the earbuds keep it across
reconnects and it applies to **every** phone, including iPhone. Set it once,
then use the buds on iOS as normal.

**Scope:** this targets the YFY firmware in the Pro 3 **V7 TB** (Airoha 1571).
Before writing, the tool reads the settings array and refuses to touch a unit
that doesn't answer on the YFY channel, so other Airoha chipsets aren't
corrupted. It is only claimed to work on the V7 TB.

::: warning
Only run this on a **Pro 3 V7 TB**. Other models aren't tested and use a
different settings layout.
:::

## What it does

- `off` — suppress the iOS popup on these earbuds.
- `on`  — bring the iOS popup back.
- `status` — read the current state without changing anything.

Every write is read back and confirmed, so you always see the real stored state.

## Quick start (one line)

Pair the earbuds to your computer first, with them **out of the case**. Then
paste this and follow the menu.

**macOS / Linux (Terminal):**

```sh
curl -fsSL https://raw.githubusercontent.com/airpodsreplicas/airreps-popup/main/install.sh | bash
```

**Windows (PowerShell):**

```powershell
irm https://raw.githubusercontent.com/airpodsreplicas/airreps-popup/main/install.ps1 | iex
```

Skip the menu with an explicit command. On macOS/Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/airpodsreplicas/airreps-popup/main/install.sh | bash -s -- off
```

On Windows, put the command in `AIRREPS_POPUP_CMD` first (the `irm | iex` form
can't take arguments directly):

```powershell
$env:AIRREPS_POPUP_CMD='off'; irm https://raw.githubusercontent.com/airpodsreplicas/airreps-popup/main/install.ps1 | iex
```

## Requirements

- Python 3.10+ — on **Windows the one-liner installs it automatically** if
  missing. On macOS/Linux install it if you don't have it.
- The earbuds paired to the computer, and **out of the case and connected**
  (or nearby and advertising, for the BLE path).
- macOS uses the system Bluetooth framework (nothing extra to install beyond the
  dependencies below). Windows/Linux use Bluetooth LE.

## Install

The one-liner above is the easiest. To install it as a normal command instead:

Mac/Linux:

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -e .
```

Or run it without installing: `python run.py status`.

## Use

On macOS it lists your paired earbuds and lets you pick one:

```sh
airreps-popup status
airreps-popup off      # turn the popup off
airreps-popup on       # turn it back on
```

Specify a device directly with `--address` (macOS/Windows both accept this):

```sh
airreps-popup off --address 07:11:31:10:81:90
```

On Windows/Linux the popup-capable buds are found by Bluetooth LE. Pass a name
filter with `--name "AirPods"` if several are nearby:

```sh
python run.py off --name "AirPods" --transport ble
```

### Transports

- `--transport auto` (default): RFCOMM on macOS, BLE on Windows/Linux.
- `--transport rfcomm`: macOS only, works even while the buds are connected.
- `--transport ble`: Bluetooth LE, any OS. The buds must be advertising
  (out of the case, not connected to another host).

## Notes and limits

- iOS shows the popup when the buds connect. `off` removes it, `on` restores
  the default. It survives power cycles and re-pairing.
- RFCOMM is exclusive: if FlyCC (on a phone) is connected at the same time, the
  Mac may fail to open the channel. Disconnect FlyCC first.
- The flag is one vendor setting among the settings array. This tool touches
  only `id 3` and leaves the rest alone.

## How it works

A small binary protocol (Airoha RACE, vendor command `0x2100`):

```
read all   : 05 5A 03 00 00 21 0A
set id 3   : 05 5A 08 00 00 21 0F 03 00 00 <0|1> 00
```

`id 3` is the popup flag: `0` = popup on, `1` = popup suppressed. See
`airreps_popup/protocol.py`.

## Develop

```sh
python -m unittest discover -s tests -v
```

Modules: `airreps_popup/protocol.py` (frames), `airreps_popup/transport/`
(RFCOMM on macOS, BLE elsewhere), `airreps_popup/devices.py` (device picker).

## License

MIT.
