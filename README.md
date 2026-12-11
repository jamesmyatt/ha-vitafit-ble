# Vitafit for Home Assistant

Local Bluetooth integration for Vitafit smart scales, using the [vitafit-ble](https://github.com/jamesmyatt/vitafit-ble) library. It works with ESPHome Bluetooth proxies.

The integration connects to the scale and reads a weigh-in every time the scale wakes, except when the scale already has another Bluetooth connection, and for a [cooldown](#options) (60 s by default) after a successful weigh-in. Hence, the first weigh-in after waking the scale is usually read by Home Assistant (which also [sets the mode](#weight-only-mode)), but a repeat weigh-in within the cooldown isn't, which leaves it free for another device, such as the Vitafit app. See [How it works](#how-it-works).

Unofficial; not affiliated with Vitafit.

## Supported models

- Vitafit VT701 body fat scale

The library's [supported devices](https://vitafit-ble.readthedocs.io/en/latest/supported_devices.html) page has the details. To request another model, open an issue there.

## Sensors

| Sensor           | Unit | Notes                                                                          |
| ---------------- | ---- | ------------------------------------------------------------------------------ |
| Weight           | kg   | The last weigh-in, to 0.01 kg                                                  |
| Impedance        | ohm  | The last weigh-in, whole-body. Unknown if you stepped off early or wore socks. |
| Real-time weight | kg   | The weight as it settles, while connected. Not in long-term statistics.        |
| Signal strength  | dBm  | Diagnostic; disabled by default                                                |

Weight and impedance are updated at every weigh-in, even when the reading is the same as last time, so automations can trigger on each weigh-in.

The integration does not calculate body composition or assign readings to people. Build these from the weight and impedance sensors with templates or automations (see [Examples](#examples)).

## Use cases

- Keep your weight history in Home Assistant, without the Vitafit app or a cloud account.
- Graph weight trends on a dashboard, from the long-term statistics.
- Send a notification, or a reading to another service, after each weigh-in.
- Calculate BMI or body composition with your own templates.
- Show the real-time weight on a wall tablet while you stand on the scale.

## Weight-only mode

The **Weight-only mode** switch (under the device's configuration entities) does the same as the Vitafit app's "Weight Only Mode": the scale passes no current through the body, so impedance is not measured. The manual recommends it if you are pregnant, have a pacemaker, or other internal device.

- Default setting is "on" for new scales. Impedance isn't measured unless you turn it off.
- The current setting applies to every Home Assistant weigh-in. A change applies from the next weigh-in that Home Assistant reads.
- The mode can't be read from the scale, so Home Assistant and each app have their own independent setting.
- The scale remembers the mode, so it applies to every weigh-in until Home Assistant or an app next connects.
- The mode is set before the weight is read, so it's not possible to change the mode based on the weight.

## Options

To change these, go to **Settings → Devices & services → Vitafit**, then select **Configure** (the cog) on the scale. A change applies from the scale's next wake, without a restart.

| Option                    | Default | Notes                                                                                                                         |
| ------------------------- | ------- | ----------------------------------------------------------------------------------------------------------------------------- |
| Cooldown after a weigh-in | 60 s    | 5 to 600 s. After a weigh-in that gave a weight, the scale isn't read again for this long. See [How it works](#how-it-works). |

## Requirements

- Home Assistant 2026.9 or later.
- A Bluetooth adapter or an ESPHome Bluetooth proxy within range of the scale. A proxy needs `active: true`, because the integration has to connect to the scale.

<!-- ha-marketplace:exclude-start -->

## Installation

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jamesmyatt&repository=ha-vitafit-ble&category=integration)

In the Marketplace of your Home Assistant, search for **Vitafit** and install **Vitafit**.

The Marketplace needs Home Assistant 2026.11 or later.
For earlier versions, use [HACS](https://www.hacs.xyz/) or install manually in `custom_components`.

<!-- ha-marketplace:exclude-end -->

## Setup

1. Step on the scale to wake it.
2. Home Assistant discovers it and shows a notification: **Settings → Devices & services → Discovered → Vitafit**. You can also add it manually: **Add integration → Vitafit**.
3. On the device page, under **Configuration**, check the **Weight-only mode** switch. It's on by default; leave it on if you are pregnant, have a pacemaker, or other internal device.

## How it works

1. Stepping on the scale wakes it and makes it advertise.
2. The integration then connects through the nearest connectable adapter or proxy. If none can reach the scale, it raises a repair (see [Troubleshooting](#troubleshooting)).
3. It sets the measurement mode.
4. It waits up to 30 s for a stable weight.
5. It acknowledges the weight.
6. It waits up to 10 s for impedance, then disconnects.

Readings within the [cooldown](#options) (60 s by default) after the previous successful weigh-in are ignored, so a weigh-in is not read twice. This also leaves a window for another device or app to take a measurement. After a weigh-in that gives no weight, Home Assistant waits until the scale sleeps, then reads the next wake straight away.

Weight and impedance keep the last weigh-in while the scale is asleep and after a Home Assistant restart. A weigh-in without a stable weight, or a failed connection, leaves them unchanged. Real-time weight is only available while connected, and signal strength only while the scale is advertising.

## Examples

Replace `sensor.vitafit_vt701_aa60_weight` with your weight sensor's entity ID.

Notify your phone after each weigh-in:

```yaml
automation:
  - alias: Weigh-in notification
    triggers:
      - trigger: state
        entity_id: sensor.vitafit_vt701_aa60_weight
    conditions:
      # Skip the sensor being removed or added, at startup or when the integration reloads.
      - "{{ trigger.from_state and trigger.to_state and trigger.to_state.state | is_number }}"
    actions:
      - action: notify.mobile_app_your_phone
        data:
          message: "Weight: {{ trigger.to_state.state }} kg"
```

A BMI sensor, for someone 1.75 m tall:

```yaml
template:
  - sensor:
      - name: BMI
        unit_of_measurement: kg/m²
        state_class: measurement
        state: "{{ (states('sensor.vitafit_vt701_aa60_weight') | float / 1.75 ** 2) | round(1) }}"
        availability: "{{ has_value('sensor.vitafit_vt701_aa60_weight') }}"
```

## Known limitations

- Weight is always reported in kg. The scale keeps whichever display unit it is set to (kg, lb or st).
- Two weigh-ins within the [cooldown](#options) (60 s by default): only the first is read. Lower the cooldown to read both.

## Troubleshooting

- **The scale isn't discovered:** step on it to wake it. It only advertises while it's awake. A Bluetooth adapter or proxy must be in range, and an ESPHome proxy needs `active: true`.
- **The weight doesn't update:** stay on the scale until the weight is stable. Check that a connectable adapter or proxy is in range. If the Vitafit app is open nearby, it may connect to the scale first.
- **A repair says the scale requires a connectable Bluetooth adapter or proxy:** Home Assistant can see the scale, but only through adapters or proxies that can't connect to it, so it can't read weigh-ins. Add an adapter or proxy that can connect, within range of the scale, or set `active: true` under `bluetooth_proxy` in your ESPHome proxy's configuration and install it. The repair clears at the next weigh-in that Home Assistant can read. Its details say which adapters and proxies can see the scale.
- **Impedance is unknown:** check that **Weight-only mode** is off (it's on by default). Stand barefoot on the four electrodes, and stay on until impedance is measured.
- **Reporting a problem:** on the integration's page, choose **⋮ → Enable debug logging**, weigh in, then disable it to download the log. Attach the log and the diagnostics (**⋮ → Download diagnostics** on the same page) to an [issue](https://github.com/jamesmyatt/ha-vitafit-ble/issues).

## Removal

**Settings → Devices & services → Vitafit → ⋮ → Delete**, then remove **Vitafit** in **Settings → Marketplace**.

## Acknowledgements

This integration has been created with the assistance of Claude Code and Opus 5.5.

## Licence

MIT
