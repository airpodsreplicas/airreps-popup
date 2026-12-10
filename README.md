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
- `serial` — show the serial number.
- `serial <value>` — set a new serial number (written to both buds).

Every write is read back and confirmed, so you always see the real stored state.

### Serial number

The serial (shown in iOS About and in Bluetooth settings) is firmware data, same
as the popup. To change it:

```sh
airreps-popup serial                 # show the current serial
airreps-popup serial QXNRHHYXP6      # set a new one (ASCII, max 30 chars)
```

It's written to both earbuds and read back. The new value shows after you
reconnect or re-pair. The left/right per-bud serials are baked per unit and are
not changed by this.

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

- A working internet connection. The one-liner **installs Python 3.10+
  automatically** if it's missing (both macOS and Windows).
- The earbuds paired to the computer, and **out of the case and connected**
  (or nearby and advertising, for the BLE path).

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

On Windows it lists your paired Bluetooth earbuds and lets you pick one (like the
Mac). You can also pass the address directly:

```powershell
airreps-popup off --address 07:11:31:10:81:90
```

### Transports

- `--transport auto` (default): Bluetooth Classic RFCOMM on macOS and Windows.
- `--transport rfcomm`: the normal path on macOS/Windows.
- `--transport ble`: Bluetooth LE fallback (best on Linux). The buds must be
  advertising (out of the case, not connected to another host) — but on these
  buds RACE lives on Classic, so RFCOMM is preferred.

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
(RFCOMM on macOS/Windows, BLE fallback), `airreps_popup/devices.py` (device picker).

## License

MIT.
