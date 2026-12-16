# Wireless radio lab — learning plan

Hands-on path to understand how Wi‑Fi and Bluetooth radios, packets, and Linux services fit together. Sparked by hardening `home-thinkpad` as a homeserver (disabling CUPS / Bluetooth / ModemManager) and asking how those radios actually work.

**Budget:** ~€80 ceiling, optimize downward. Soldering OK (prefer pre-pinned parts).  
**Constraint:** Do experiments on a throwaway machine / ESP32 — not on the homeserver (Caddy, Tailscale, Docker).

---

## Goal

Build intuition for:

1. Radio vs daemon vs app (e.g. Bluetooth radio → kernel/BlueZ → `bluetoothd` → D-Bus → apps).
2. Why Wi‑Fi carries more data than Bluetooth (bands, channel width, power, purpose).
3. What a packet/frame is, and that people/committees design those formats (IEEE 802.11, Bluetooth SIG).
4. Local IPC vs network ports (D-Bus is not “Bluetooth TCP”).

---

## Concepts to keep straight

| Idea | Short version |
|------|----------------|
| **Wi‑Fi (WLAN)** | Network pipe: PC ↔ router; 2.4 / 5 / (often) 6 GHz; high throughput |
| **Bluetooth** | Device link: PC ↔ nearby gadgets; mostly 2.4 GHz; low power, low bandwidth |
| **`systemctl` stop/disable** | Stop software (e.g. `bluetooth.service` / `bluetoothd`) |
| **`rfkill block`** | Soft-kill the radio hardware path |
| **D-Bus** | Local message bus; apps call system services without opening internet ports |
| **Standards** | IEEE 802.11 (Wi‑Fi), Bluetooth SIG; PHY + MAC + profiles |

---

## What to learn (theory ladder)

Use lightly alongside projects — don’t block building on books.

1. **Foundations** — bits/bytes, what a packet is (header + payload + checksum), OSI / TCP-IP layers.
2. **Digital comms (intro)** — frequency, bandwidth, noise/SNR, modulation at a cartoon level, why 2.4 GHz is crowded.
3. **Networks** — Ethernet framing, MAC, IP, TCP/UDP/ports (contrast with BLE/D-Bus). Good default: Kurose & Ross *Computer Networking* (selected chapters).
4. **Wireless** — 802.11 STA/AP; Bluetooth Classic vs BLE; pairing/GATT at overview level; WPA2/3 and BT pairing threats at high level.
5. **Optional deep** — coding/info theory, Linux drivers, SDR / RF front-ends — only after the ESP32 lab feels natural.

---

## Project choice (optimized under €80)

### Primary: ESP32 “two-radio lab” (~€20–35)

One board that does **Wi‑Fi + BLE**. Build **sensor → two paths**:

1. Read temperature/humidity (or a stub value at first).
2. **Path A (Wi‑Fi):** tiny HTTP or MQTT page on the LAN — “network pipe.”
3. **Path B (BLE):** advertise/notify the same value to a phone — “device link.”
4. Later: custom binary frame `{magic, seq, temp, crc}` over BLE UART or ESP-NOW — toy packet design.
5. Capture the Wi‑Fi side with Wireshark from a PC on the same LAN.

### Stretch if budget remains: RTL-SDR (~€30–40)

See spectrum (FM, ADS‑B, 2.4 GHz energy qualitatively). Not required for evenings 1–3.

### Skip for now

Second ESP32, OLED kits, nRF dongle (ESP32 already does BLE), Raspberry Pi 4 as the first buy.

---

## Shopping list (approx. EU prices)

### Must-have

| Item | Why | Approx |
|------|-----|--------|
| ESP32 DevKit (WROOM-32 or C3, **headers pre-soldered**) | Wi‑Fi + BLE | €6–12 |
| USB data cable | Flash + serial monitor | €2–5 |
| Half breadboard + jumper wires | Wire sensor without fighting | €5–8 |
| Sensor: BME280 (I²C) or DHT22 | Real payload | €3–8 |

**Lean target:** ~€25–35

### Nice-to-have

| Item | Why | Approx |
|------|-----|--------|
| RTL-SDR Blog V3 (or similar) + antenna | “See the air” | €30–40 |
| Cheap soldering iron + solder | Only if you don’t own one; keep soldering minimal | €15–25 |

**Full story (ESP32 + SDR):** ~€55–70 — leave ~€10 slack for cables/wrong pins.

### Software (free)

- PlatformIO or Arduino IDE  
- Phone: nRF Connect (BLE)  
- PC: Wireshark; CubicSDR or GQRX if using RTL-SDR  
- Linux tools (any spare machine): `bluetoothctl`, `iw`, `nmcli`, `rfkill`

---

## Three-evening plan

### Evening 1 — Bring-up + Wi‑Fi

- Blink + serial console.
- Join home Wi‑Fi; serve a “hello” webpage (or print IP + stub JSON).
- Optional: Wireshark on a PC — find DHCP / DNS / your HTTP.

### Evening 2 — BLE path

- BLE notify (or simple UART-over-BLE) to phone.
- Compare feel vs Wi‑Fi: range, setup, throughput, when you’d pick each.

### Evening 3 — Sensor + toy packets

- Wire BME280/DHT; read values.
- Same value over Wi‑Fi and BLE.
- Define a tiny frame: magic, sequence, payload, CRC; send and verify on the receiver.
- Optional: park RTL-SDR nearby and watch 2.4 GHz activity while transmitting.

---

## Later project ideas (after the core)

| Project | Learns |
|---------|--------|
| Wireshark treasure hunt on your own hotspot/lab SSID | Encapsulation, headers |
| Pi/`hostapd` mini AP lab (throwaway Pi only) | AP vs client, DHCP, NAT |
| Two-node ESP-NOW or serial “dumb link” with retries | Why standards exist |
| SDR deeper: FM → ADS‑B → Wi‑Fi energy | Frequency is physical |

---

## Homeserver context (origin of the thread)

On `home-thinkpad` (homeserver role), safe-to-drop desktop leftovers discussed:

1. **CUPS** (`cups.service`, `cups-browsed`, `cups.socket`) — done / in progress  
2. **Bluetooth** + optional `rfkill block bluetooth`  
3. **ModemManager**  
4. Later candidates: Avahi, OpenVPN (if unused), apport/update-notifier noise  

Keep: `thermald`, SSH, NetworkManager (or NIC owner), Docker/containerd, Caddy, Tailscale, app units.  
Fleet note at plan time: reboot/kernel update pending mattered more than unit pruning for health.

Do **not** run `hostapd` / aggressive `rfkill` experiments on that box.

---

## Success criteria

- [ ] Explain Wi‑Fi vs Bluetooth bands and purpose in your own words  
- [ ] Explain `systemctl` vs `rfkill` vs D-Bus without mixing them up  
- [ ] ESP32 serves a value over Wi‑Fi and notifies it over BLE  
- [ ] Point at a Wireshark frame and name at least two header layers  
- [ ] Invent and verify a toy packet with seq + checksum  

---

## Open choices

- Board: classic ESP32-WROOM vs ESP32-C3 (either fine; C3 is RISC-V + good BLE/Wi‑Fi for learning).  
- Sensor: BME280 (I²C, nicer) vs DHT22 (cheaper, fussier).  
- Buy SDR now or after evening 3.

---

## Log pointer

Dated notes go in `log.md`. Code and flash sketches live under `scratch/`.
