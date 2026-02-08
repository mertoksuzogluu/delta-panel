# Mertsis PLC Panel

Sahada çalışan makinelerdeki PLC’lerden veri okuyup yazarak operatörün ölçü/set değeri girip **Apply** ile PLC’ye komut gönderebildiği, durum/alarm görebildiği **Windows EXE** panel uygulaması.

- **MVP:** Tek makine, Modbus TCP, 10–30 tag okuma/yazma + “ölçüye git” (Apply) fonksiyonu.
- **Sonra:** Çoklu makine, Siemens S7, OPC UA.

---

## Gereksinimler

- Python 3.11+
- Windows 10/11 (EXE için)

---

## Kurulum

```bash
cd mertsis-plc-panel
pip install -r requirements.txt
```

---

## Delta PLC — eşzamanlı okuma/yazma

Bu panel **Delta DVP** (ve Ethernet’li Delta) PLC’ler için **Modbus TCP** ile eşzamanlı okuma ve yazma yapar.

- **Okuma:** Periyodik (config'te `poll_ms`) — tüm tag'ler sürekli okunur, tabloda canlı görünür.
- **Yazma:** Setpoint + "Uygula" veya "Doğrudan yaz" (tek tag seç → değer → Yaz). Her yazma audit log'a alınır; okuma döngüsü devam eder.

Haberleşme özeti:

- **Port:** 502 (sabit)
- **IP:** Örn. 192.168.0.5 (cihaza göre)
- **Unit ID:** Genelde 1
- **D register:** Holding register; **Dn** → adres **40001 + n** (örn. D100 = 40101)
- **Float (32 bit):** 2 word, `endian: "big"`, `words: 2`

- **Seri (DVP 14SS2 vb.):** `protocol: "modbus_rtu"`, `serial_port: "COM3"`, 9600 7E1 — örnek: **configs/machine_delta_serial.yaml**

Detay ve adres eşlemesi: **[configs/DELTA_PLC_HABERLESME.md](configs/DELTA_PLC_HABERLESME.md)**  
Örnek config’ler: **machine_delta_example.yaml** (TCP), **machine_delta_serial.yaml** (seri)

---

## Config düzenleme

Makine ve tag tanımları **configs/** altında YAML ile:

- **configs/machine_example.yaml** — Modbus TCP örnek (gerçek PLC IP’si ile düzenleyin).
- **configs/machine_simulate.yaml** — PLC yokken UI testi (`protocol: simulate`).

Düzenlenecekler:

- `machine.host` — PLC IP (Modbus TCP).
- `machine.port` — 502 (varsayılan).
- `tags` — adres, tip (float/int/bool), area (holding_register, coil, discrete_input, input_register).
- `ui.setpoints` — hangi tag’ler setpoint olacak, label, min/max/step.

Detaylı alan açıklamaları için `app/core/config.py` içindeki `TagConfig`, `MachineConfig`, `SetpointUIConfig` modellerine bakın.

---

## Çalıştırma

**Geliştirme (Python ile):**

```bash
# Proje kökünden
python -m app.main
# veya belirli config:
python -m app.main configs/machine_simulate.yaml
```

**Simulate mod (PLC yokken test):**  
`configs/machine_simulate.yaml` kullanın veya `machine_example.yaml` içinde `protocol: "simulate"` yapın. Değerler rastgele/sabit döner, yazma bellekte tutulur.

**EXE (paketlenmiş):**

```powershell
.\scripts\build_exe.ps1
# Çıktı: dist\MertsisPLCPanel.exe
```

EXE’yi sahada kopyalayıp çalıştırın. Config’i EXE ile aynı dizinde **configs/** klasöründe tutun veya spec’teki `datas` ile paketlenmiş config’i kullanın.

---

## Klasör yapısı

```
mertsis-plc-panel/
  app/
    main.py              # Giriş
    core/                # Config, tag model, audit, scheduler
    drivers/             # base, modbus_tcp, s7, opcua, simulate
    services/            # connection, tag, command
    ui/                  # main_window, widgets
  configs/
    machine_example.yaml
    machine_simulate.yaml
  scripts/
    build_exe.ps1
  logs/                 # Uygulama log + audit.db (çalıştırma sonrası)
  requirements.txt
  README.md
```

---

## Apply handshake (ölçüye git)

1. Kullanıcı setpoint girer (örn. Hedef mm) → **Uygula**.
2. Uygulama `Cmd.Target_mm` ve gerekli Cmd tag’lerini yazar.
3. `Cmd.Apply = 1` yazar.
4. `Status.Busy` / `Status.Done` / `Status.Error` okur (timeout 30 s).
5. **Done** gelirse `Cmd.Apply = 0` yapar; **Error** gelirse `Status.ErrorCode` okur, kullanıcıya gösterir.
6. Her yazma **audit log** (SQLite + metin log) ile kaydedilir.

---

## Sahada devreye alma

1. PLC IP’sini config’e yazın; gerekirse `unit_id`, `port` ayarlayın.
2. Tag adreslerini (holding register, coil, discrete input) PLC programına göre config’te eşleyin.
3. EXE veya `python -m app.main` ile çalıştırın; bağlantı ışığı yeşil olmalı.
4. Setpoint girip **Uygula** ile test edin.
5. Log ve audit: `logs/plc_panel.log`, `logs/audit.db`.

---

## Güvenlik / dayanıklılık

- Timeout/retry: config’te `timeout_sec`, `retry_count`; driver’da timeout’lu okuma/yazma.
- Bağlantı koptuğunda UI donmaz; arka planda periyodik okuma devam eder, **Yeniden Bağlan** ile tekrar deneyebilirsiniz.
- Yazma işlemleri audit log’a alınır: kullanıcı, tag, eski/yeni değer, sonuç, hata.

---

## Genişletme

- **S7 / OPC UA:** `app/drivers/s7.py` ve `opcua.py` şu an placeholder; `BasePLCDriver` arayüzünü uygulayıp `app/drivers/__init__.py` içinde `create_driver` ile seçilebilir.
- **Çoklu makine:** Config’i makine listesi yapıp UI’de makine seçimi eklenebilir; her makine için ayrı `ConnectionService` + driver.
