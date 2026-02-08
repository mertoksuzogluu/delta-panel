# Delta PLC — Modbus TCP Haberleşme Özeti

Bu proje **Delta DVP serisi** (ve Ethernet destekli diğer Delta PLC’ler) ile **Modbus TCP** üzerinden haberleşecek şekilde kullanılabilir. Aşağıdaki değerler yaygın varsayılanlardır; cihazınızın dokümanına göre kontrol edin.

---

## Bağlantı parametreleri

| Parametre      | Değer / Açıklama |
|----------------|-------------------|
| **Protokol**   | Modbus TCP        |
| **Port**       | **502** (standart; Delta’da genelde sabit) |
| **Varsayılan IP** | Sık kullanılan: **192.168.0.5** (model/yazılım ile değişebilir) |
| **Unit ID / Slave** | Çoğu örnekte **1**; ISPSoft / cihaz ayarından doğrulanmalı |

Ağ ayarları: **Ethernet > Modbus > TCP/IP** (ISPSoft / ilgili Delta yazılımı). PLC ve panel aynı ağda olmalı.

---

## Register alanları (Delta DVP)

Delta DVP’de **D (data register)** kelime cihazları Modbus **holding register (4x)** ile eşlenir. X, Y, M, S vb. bit cihazları coil / discrete input alanlarına map edilir; eşleme **Modbus TCP mapping table** (Options > Modbus TCP mapping table) üzerinden yapılır.

### Holding register (D register)

- **Modbus adres:** 4xxxx (1-based), örn. **40001** = ilk holding register.
- **Yaygın eşleme:** D0 → 40001, D1 → 40002, … D100 → **40101**.
- Yani: **D[n]** için Modbus adres = **40001 + n** (1-based).  
  Bizim driver’da `address: 40001` = D0, `address: 40101` = D100.

### Float (32 bit) okuma/yazma

- Delta’da 32 bit veri genelde **ardışık iki D** (2 word) ile tutulur.
- Modbus’ta **2 holding register** (örn. 40001–40002) ile okunur/yazılır.
- **Byte/word sırası:** Cihaz dokümanına bakın; genelde **big-endian** (high word önce). Config’te `endian: "big"`, `words: 2` kullanılır.

### Coil / discrete input (X, Y, M, S vb.)

- Bit cihazları Modbus **coil (0x)** veya **discrete input (1x)** ile eşlenir.
- Adres aralıkları model ve mapping table’a göre değişir; dokümandaki “Modbus Address Table” veya mapping tablosundan alınmalı.

---

## Eşzamanlı okuma ve yazma (panel)

Panel açıkken: **Okuma** — config'teki `poll_ms` aralıkla tüm tag'ler PLC'den okunur; **Yazma** — Setpoint + Uygula veya "Doğrudan yaz" (tek tag, değer, Yaz). Okuma periyodik, yazma ayrı thread; birbirini bloklamaz.

---

## Projede kullanım

1. **configs/** altında makine config’inde:
   - `protocol: "modbus_tcp"`
   - `host:` PLC IP (örn. `192.168.0.5`)
   - `port: 502`
   - `unit_id: 1` (cihazda farklı tanımlıysa değiştir)
2. **tags** bölümünde:
   - D register’lar için `area: "holding_register"`, `address: 40001 + n` (Dn için).
   - 32 bit float için `type: "float"`, `words: 2`, `endian: "big"`.
   - Bit için `area: "coil"` veya `"discrete_input"`, adresi mapping table’dan alın.
3. **Örnek:** `configs/machine_delta_example.yaml` — bu yapıya uygun örnek tag’ler vardır.

---

## Resmi kaynaklar

- **DVP-PLC Application Manual** (Modbus, cihaz numaralandırma):  
  [Delta DVP-PLC Manual](https://filecenter.deltaww.com/Products/download/06/060301/Manual/DELTA_IA-PLC_DVP-PLC_PM_EN_20200605.pdf)
- **Modbus Address Table** (DVP serisi): Model bazlı adres tabloları için Delta dokümanları veya “Modbus Address Table Delta DVP” araması.
- **Modbus TCP mapping:** ISPSoft / DIADesigner içinde **Options > Modbus TCP mapping table** ile adres ve veri formatı seçimi.

---

## Özet

| İhtiyaç           | Değer / not |
|-------------------|-------------|
| Port              | 502         |
| IP                | Örn. 192.168.0.5 (cihaza göre) |
| Unit ID           | Genelde 1   |
| D register adres  | 40001 + n (Dn) |
| Float             | 2 word, endian: big (dokümana göre) |
| Bit (X,Y,M)       | Mapping table’dan coil/discrete adresi |

Bu bilgilerle mevcut **Modbus TCP** driver’ı Delta PLC ile kullanılabilir; ek driver yazmaya gerek yok.

---

## Seri port (Modbus ASCII/RTU) — DVP 14SS2 vb.

Ethernet'siz Delta DVP (örn. **DVP 14SS2**) ile **seri port** üzerinden haberleşen açık kaynak örnek:

- **[MRTUNC/python-delta-plc-communication](https://github.com/MRTUNC/python-delta-plc-communication)**
  - **Bağlantı:** RS232/COM, **9600 baud, 7 data bit, even parity, 1 stop bit** (7E1).
  - **Protokol:** Modbus ASCII (komut örn. `:01050500FF00F6\r\n` = slave 01, func 05, coil yaz).
  - **İçerik:** Y0–Y5 tek coil yazma (ON/OFF), 8 çıkış okuma (func 01), 8 giriş okuma (func 02).
  - **Kütüphane:** `serial` + `bitstring`; frame'ler elle oluşturuluyor.

Bu proje şu an **sadece Modbus TCP** destekliyor. Seri kullanacaksanız: PLC'yi Ethernet–seri dönüştürücü ile ağa alıp Modbus TCP kullanın; veya ileride **Modbus RTU** driver eklenip config'te `protocol: "modbus_rtu"` ile MRTUNC tarzı seri haberleşme entegre edilebilir.
